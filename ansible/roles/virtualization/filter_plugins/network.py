import ipaddress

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
    subnet conflict detection.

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
class FilterModule:
    def filters(self):
        return {
            "external_interface_subnets": external_interface_subnets,
            "verify_gateway_address": verify_gateway_address
        }
