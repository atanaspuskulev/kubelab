import ipaddress

def external_interface_subnets(
        interfaces,
        verified_bridge,
        gateway,
        prefix):
    subnets = []

    for interface in interfaces:
        for addr in interface.get("addr_info", []):
            if addr["family"] != "inet":
                continue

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

class FilterModule:
    def filters(self):
        return {
            "external_interface_subnets": external_interface_subnets
        }
