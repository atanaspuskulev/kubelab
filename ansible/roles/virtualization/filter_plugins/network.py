import ipaddress
import re
from collections.abc import Mapping

def external_interface_subnets(
        interfaces,
        verified_bridge,
        gateway,
        prefix):
    """Discover external IPv4 subnets configured on host interfaces.

    Collect unique IPv4 subnets from host network interfaces, excluding
    only the expected gateway address on the verified Kubelab bridge.

    Used during network validation to detect potential subnet conflicts
    before provisioning the Kubelab network.

    Args:
        interfaces (list[dict]): Host interfaces discovered using
            the `ip -j -d addr show` command.
        verified_bridge (str | None): Name of the verified Kubelab
            bridge, or None if no bridge has been verified.
        gateway (str): Expected Kubelab IPv4 gateway address.
        prefix (int): Expected Kubelab network prefix length.

    Returns:
        list[str]: Unique external IPv4 subnets in CIDR notation,
            preserving discovery order.

    Raises:
        ValueError: If an IPv4 address or prefix cannot be parsed
            by ipaddress.ip_network().
    """

    subnets = []

    for interface in interfaces:
        for addr in interface.get("addr_info", []):
            if addr["family"] != "inet":
                continue

            # Exclude only the verified Kubelab gateway, not the entire bridge.
            if(
                 interface["ifname"] == verified_bridge 
                 and addr['local'] == gateway 
                 and addr['prefixlen'] == prefix
            ):
                 continue
            
            network = ipaddress.ip_network(
                f"{addr['local']}/{addr['prefixlen']}", 
                strict=False
            )

            subnet = str(network)

            if(subnet not in subnets):
                subnets.append(subnet)

    return subnets
def verify_gateway_address(
        interfaces, 
        verified_bridge, 
        gateway, 
        prefix):
    """Verify the expected IPv4 gateway on the Kubelab bridge.

    Confirm that the verified bridge has the expected gateway address
    and prefix before exempting its kernel-generated routes from
    subnet conflict detection. It works with the output of 
    `ip -j -4 route show table all` command.

    Args:
        interfaces (list[dict]): Discovered host network interfaces.
        verified_bridge (str | None): Name of the verified Kubelab bridge.
        gateway (str): Expected IPv4 gateway address.
        prefix (int): Expected network prefix length.

    Returns:
        bool: True if the expected gateway address and prefix are
            present on the verified bridge, otherwise False.
    """

    if verified_bridge is None:
        return False

    for interface in interfaces:
        if interface["ifname"] != verified_bridge:
            continue

        for addr in interface.get('addr_info', []):
            if (
                addr['family'] == 'inet'
                and addr['prefixlen'] == prefix
                and addr['local'] == gateway
            ):
                return True

    return False

def external_route_subnets(
        routes,
        verified_bridge,
        gateway,
        gateway_verified,
        expected_kernel_routes):
    """Discover external IPv4 subnets from host routing tables.

    Ignore default routes and exclude only expected kernel-generated
    routes associated with the verified Kubelab bridge and gateway.

    Used during network validation to detect routing conflicts before
    provisioning the Kubelab network.

    Args:
        routes (list[dict]): Discovered host IPv4 routes.
        verified_bridge (str | None): Name of the verified Kubelab bridge.
        gateway (str): Expected Kubelab IPv4 gateway address.
        gateway_verified (bool): Whether the expected gateway address
            and prefix have been verified on the bridge.
        expected_kernel_routes (list[dict]): Expected Kubelab kernel
            route definitions.

    Returns:
        list[str]: Unique external IPv4 subnets in CIDR notation,
            preserving discovery order.

    Raises:
        ValueError: If a route destination cannot be parsed as an
            IPv4 network.
    """

    subnets = []

    for route in routes:
        if "dst" not in route or route["dst"] in ["default", "0.0.0.0/0"]:
            continue

        route_definition = {
            'dst': route["dst"],
            'type': route.get("type", "unicast") ,
            'table': route.get("table", "main"),
            'scope': route.get("scope")
        }

        expected_route = (
            gateway_verified
            and verified_bridge is not None
            and route.get("dev") == verified_bridge
            and route.get("protocol") == 'kernel'
            and route.get("prefsrc") == gateway
            and "gateway" not in route
            and "nexthops" not in route
            and "nhid" not in route
            and route_definition in expected_kernel_routes
        )

        if not expected_route:
            subnet = str(ipaddress.IPv4Network(route["dst"], strict=False))

            if subnet not in subnets:
                subnets.append(subnet)

    return subnets

def find_ipv4_subnets(ip_definitions):
    """Extract IPv4 subnets from libvirt network IP definitions.

    Normalize IPv4 addresses with prefixes or netmasks into CIDR
    notation for network overlap detection. Ignore non-IPv4
    definitions while preserving subnet order and duplicates.
    This is needed to replace and simplify templating in a YAML file.

    Args:
        ip_definitions (list[dict]): Parsed libvirt network IP
            definitions. Missing address family defaults to IPv4.

    Returns:
        list[str]: IPv4 subnets in CIDR notation.

    Raises:
        ValueError: If an IPv4 address, prefix or netmask is invalid.
        KeyError: If a required IPv4 address or subnet mask is missing.
    """
    ipv4_subnets = []
    
    for ip in ip_definitions:
        ip_family = ip.get('@family', 'ipv4')

        if ip_family != 'ipv4':
            continue

        prefix = ip['@prefix'] if '@prefix' in ip else ip['@netmask']
        addr = f"{ip['@address']}/{prefix}"        
        ipv4_subnets.append(str(ipaddress.IPv4Network(addr, strict=False)))

    return ipv4_subnets

def find_dhcp_ranges(ip_definitions):
    """Extract IPv4 DHCP ranges from libvirt network IP definitions.

    Normalize single and multiple DHCP range definitions into a
    consistent list for network configuration comparison. Ignore
    non-IPv4 definitions while preserving order and duplicates.

    Args:
        ip_definitions (list[dict]): Parsed libvirt network IP
            definitions. Missing address family defaults to IPv4.

    Returns:
        list[dict]: DHCP ranges containing start and end addresses.

    Raises:
        KeyError: If a DHCP range is missing its start or end address.
    """

    ranges = []

    for ip in ip_definitions:
        ip_family = ip.get('@family', 'ipv4')
        
        if ip_family != 'ipv4':
            continue

        dhcp = ip.get('dhcp') or {}
        entries = dhcp.get('range', [])

        for entry in ([entries] if isinstance(entries, Mapping) else entries or []):
            ranges.append({
                "start": entry["@start"],
                "end": entry["@end"]
            })

    return ranges

def find_dhcp_hosts(ip_definitions):
    """Extract IPv4 DHCP host reservations from libvirt network IP definitions.

    Normalize single and multiple DHCP host definitions into a
    consistent list for network configuration comparison. Normalize
    MAC addresses to lowercase. Ignore non-IPv4 definitions while
    preserving order and duplicates.

    Args:
        ip_definitions (list[dict]): Parsed libvirt network IP
            definitions. Missing address family defaults to IPv4.

    Returns:
        list[dict]: DHCP host reservations containing name, MAC
            address and IP address. Missing attributes are
            represented by None.
    """

    hosts = []

    for ip in ip_definitions:
        ip_family = ip.get('@family', 'ipv4')
                
        if ip_family != 'ipv4':
            continue

        dhcp = ip.get('dhcp') or {}
        entries = dhcp.get('host', [])

        for entry in ([entries] if isinstance(entries, Mapping) else entries or []):
            mac = entry.get("@mac")

            hosts.append({
                "name": entry.get("@name"),
                "mac": mac.lower() if mac is not None else None,
                "ip": entry.get("@ip")
            })

    return hosts

def index_dhcp_hosts(hosts):
    """Index DHCP host reservations by MAC address.

    Prepare DHCP reservations for configuration comparison using
    normalized MAC addresses as reservation identifiers.

    Reject missing and duplicate MAC addresses to prevent ambiguous
    reconciliation operations.

    Args:
        hosts (list[dict]): Normalized DHCP host reservations.

    Returns:
        dict[str, dict]: DHCP reservations indexed by lowercase
            MAC address.

    Raises:
        ValueError: If a reservation has a missing, invalid or
            duplicate MAC address.
    """

    indexed_hosts = {}

    for host in hosts:
        mac = host.get("mac")

        if (
            not isinstance(mac, str)
            or not re.fullmatch(r"(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}", mac)
        ):
            raise ValueError(
                "DHCP host reservation has a missing or invalid MAC address."
            )

        mac = mac.lower()

        if mac == "00:00:00:00:00:00" or int(mac[:2], 16) & 1:
            raise ValueError(
                f"Invalid unicast DHCP host MAC address: {mac}"
            )

        if mac in indexed_hosts:
            raise ValueError(
                f"Duplicate DHCP host MAC address: {mac}"
            )

        indexed_hosts[mac] = {
            **host,
            "mac": mac
        }

    return indexed_hosts

def plan_dhcp_host_changes(actual_hosts, desired_hosts):
    """Calculate changes required to reconcile DHCP host reservations.

    Compare actual and desired DHCP reservations by MAC address.
    Identify reservations that must be added, modified or deleted
    without modifying either input collection.

    Args:
        actual_hosts (list[dict]): Discovered DHCP host reservations.
        desired_hosts (list[dict]): Desired DHCP host reservations.

    Returns:
        dict[str, list[dict]]: Planned add, modify and delete
            operations.

    Raises:
        ValueError: If either collection contains missing,
            invalid or duplicate MAC addresses.
    """

    actual = index_dhcp_hosts(actual_hosts)
    desired = index_dhcp_hosts(desired_hosts)

    actual_ips = index_dhcp_host_ips(actual_hosts)
    index_dhcp_host_ips(desired_hosts)

    actual_names = index_dhcp_host_names(actual_hosts)
    index_dhcp_host_names(desired_hosts)

    changes = {
        "add": [],
        "modify": [],
        "delete": []
    }

    for mac, host in desired.items():
        if mac not in actual:
            changes["add"].append(host)
        elif actual[mac] != host:
            changes["modify"].append(host)

    for mac, host in actual.items():
        if mac not in desired:
            changes["delete"].append(host)

    for operation in ("modify", "add"):
        for host in changes[operation]:
            current_ip_owner = actual_ips.get(host["ip"])
            current_name_owner = actual_names.get(
                host["name"].lower().rstrip(".")
            )

            for attribute, value, owner in (
                ("IP", host["ip"], current_ip_owner),
                ("name", host["name"], current_name_owner)
            ):
                if (
                    owner is not None
                    and owner != host["mac"]
                    and owner in desired
                ):
                    raise ValueError(
                        f"Cannot assign DHCP {attribute} {value} to "
                        f"{host['mac']}: currently reserved by {owner}."
                    )

    return changes

def index_dhcp_host_ips(hosts):
    """Index DHCP reservation IP addresses by their owning MAC.

    Detect ambiguous IPv4 address assignments before planning
    DHCP reconciliation operations.

    Args:
        hosts (list[dict]): Normalized DHCP host reservations.

    Returns:
        dict[str, str]: IPv4 addresses mapped to their owning
            normalized MAC addresses.

    Raises:
        ValueError: If a reservation contains an invalid IPv4
            address or a duplicate IP assignment.
    """

    indexed_ips = {}

    for mac, host in index_dhcp_hosts(hosts).items():
        ip = host.get("ip")

        if not isinstance(ip, str):
            raise ValueError(
                f"Missing or invalid DHCP host IP address for {mac}"
            )

        try:
            ip = str(ipaddress.IPv4Address(ip))
        except ValueError as exc:
            raise ValueError(
                f"Invalid DHCP host IP address for {mac}: {ip}"
            ) from exc

        if ip in indexed_ips:
            raise ValueError(
                f"Duplicate DHCP host IP address: {ip}"
            )

        indexed_ips[ip] = mac

    return indexed_ips

def index_dhcp_host_names(hosts):
    """Index DHCP reservation hostnames by their owning MAC.

    Compare hostnames case-insensitively to detect ambiguous
    reservation identities.

    Args:
        hosts (list[dict]): Normalized DHCP host reservations.

    Returns:
        dict[str, str]: Hostnames mapped to normalized MAC addresses.

    Raises:
        ValueError: If a hostname is missing, invalid or duplicated.
    """

    indexed_names = {}

    for mac, host in index_dhcp_hosts(hosts).items():
        name = host.get("name")

        if (
            not isinstance(name, str)
            or not name
            or name != name.strip()
        ):
            raise ValueError(
                f"Missing or invalid DHCP host name for {mac}"
            )

        name = name.lower().rstrip(".")

        if not name:
            raise ValueError(
                f"Invalid DHCP host name for {mac}"
            )

        if name in indexed_names:
            raise ValueError(
                f"Duplicate DHCP host name: {name}"
            )

        indexed_names[name] = mac

    return indexed_names

class FilterModule:
    def filters(self):
        return {
            "external_interface_subnets": external_interface_subnets,
            "verify_gateway_address": verify_gateway_address,
            "external_route_subnets": external_route_subnets,
            "find_ipv4_subnets": find_ipv4_subnets,
            "find_dhcp_ranges": find_dhcp_ranges,
            "find_dhcp_hosts": find_dhcp_hosts,
            "plan_dhcp_host_changes": plan_dhcp_host_changes
        }
