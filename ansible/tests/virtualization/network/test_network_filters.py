import unittest
from copy import deepcopy

from roles.virtualization.filter_plugins.network import (
    external_interface_subnets,
    verify_gateway_address,
    external_route_subnets,
    find_ipv4_subnets,
    find_dhcp_ranges,
    find_dhcp_hosts,
    index_dhcp_hosts,
    plan_dhcp_host_changes,
    index_dhcp_host_ips,
    index_dhcp_host_names
)

class TestExternalInterfaceSubnets(unittest.TestCase):
    def test_empty_interfaces(self):
        result = external_interface_subnets(
            [],
            None,
            "172.22.0.1",
            24
        )

        self.assertEqual(result, [])

    def test_single_ipv4_interface_without_known_bridge(self):
        interface = [
            {
                "ifname": "eth0",
                "addr_info": [{
                    "family": "inet",
                    "local": "192.168.1.120",
                    "prefixlen": 24
                }]
            }
        ]

        result = external_interface_subnets(
            interface,
            None,
            "172.22.0.1",
            24
        )

        self.assertEqual(result, ['192.168.1.0/24'])

    def test_single_ipv4_interface(self):
            interface = [
                {
                    "ifname": "eth0",
                    "addr_info": [{
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }]
                }
            ]
    
            result = external_interface_subnets(
                interface,
                "eth0",
                "172.22.0.1",
                24
            )

            self.assertEqual(result, ['192.168.1.0/24'])
    
    def test_ipv6_interface_ignored(self):
        interface = [
            {
                "ifname": "eth0",
                "addr_info": [
                     {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    },
                    {
                        "family": "inet6",
                        "local": "::1",
                        "prefixlen": 128
                    }
                ]
            }
        ]

        result = external_interface_subnets(
            interface,
            "eth0",
            "172.22.0.1",
            24
        )

        self.assertEqual(result, ['192.168.1.0/24'])

    def test_duplicate_subnets_removed(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            },
            {
                "ifname": "eth1",
                "addr_info": [{
                    "family": "inet",
                    "local": "192.168.1.130",
                    "prefixlen": 24
                }]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            None,
            "172.22.0.1",
            24
        )

        self.assertEqual(result, ['192.168.1.0/24'])

    def test_verified_gateway_excluded(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [{
                    "family": "inet",
                    "local": "172.22.0.1",
                    "prefixlen": 24
                }]
            }
        ]
         
        result = external_interface_subnets(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )
         
        self.assertEqual(result, ['192.168.1.0/24'])

    def test_unverified_bridge_included(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [{
                    "family": "inet",
                    "local": "172.22.0.1",
                    "prefixlen": 24
                }]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            None,
            "172.22.0.1",
            24
        )
            
        self.assertEqual(result, ['192.168.1.0/24', '172.22.0.0/24'])

    def test_incorrect_gateway_address_included(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [{
                    "family": "inet",
                    "local": "172.22.0.2",
                    "prefixlen": 24
                }]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertEqual(result, ['192.168.1.0/24', '172.22.0.0/24'])

    def test_incorrect_gateway_prefix_included(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [{
                    "family": "inet",
                    "local": "172.22.0.1",
                    "prefixlen": 16
                }]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertEqual(result, ['192.168.1.0/24', '172.22.0.0/16'])

    def test_additional_bridge_address_included(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [{
                    "family": "inet",
                    "local": "172.22.0.1",
                    "prefixlen": 24
                }]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [{
                    "family": "inet",
                    "local": "172.22.0.50",
                    "prefixlen": 24
                }]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertEqual(result, ['192.168.1.0/24', '172.22.0.0/24'])

    def test_missing_addr_info(self):
        interfaces = [
            {
                "ifname": "eth0"
            },
            {
                "ifname": "eth1",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            None,
            "172.22.0.1",
            24
        )
        self.assertEqual(result, ['192.168.1.0/24'])

    def test_empty_addr_info(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": []
            },
            {
                "ifname": "eth1",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.120",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = external_interface_subnets(
            interfaces,
            None,
            "172.22.0.1",
            24
        )
        self.assertEqual(result, ['192.168.1.0/24'])

    def test_invalid_ipv4_address_raises_exception(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "192.168.1.999",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        with self.assertRaises(ValueError):
            external_interface_subnets(
                interfaces,
                None,
                "172.22.0.1",
                24
            )

class TestVerifyGatewayAddress(unittest.TestCase):
    def test_correct_bridge_gateway_and_prefix(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.1",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, True)

    def test_no_verified_bridge(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.1",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            None,
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_empty_interfaces(self):
        result = verify_gateway_address(
            [],
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_incorrect_bridge(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.1",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_incorrect_gateway(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.2",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_incorrect_prefix(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.2",
                        "prefixlen": 16
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_ipv6_only(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet6",
                        "local": "fe80::1",
                        "prefixlen": 64
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_missing_addr_info(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_empty_addr_info(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": []
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, False)

    def test_multiple_addresses(self):
        interfaces = [
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.2",
                        "prefixlen": 16
                    },
                    {
                        "family": "inet",
                        "local": "172.22.0.1",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, True)

    def test_multiple_interfaces(self):
        interfaces = [
            {
                "ifname": "eth0",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.2",
                        "prefixlen": 16
                    }
                ]
            },
            {
                "ifname": "virbr-kubelab",
                "addr_info": [
                    {
                        "family": "inet",
                        "local": "172.22.0.1",
                        "prefixlen": 24
                    }
                ]
            }
        ]

        result = verify_gateway_address(
            interfaces,
            "virbr-kubelab",
            "172.22.0.1",
            24
        )

        self.assertIs(result, True)

class TestExternalRouteSubnets(unittest.TestCase):
    def setUp(self) -> None:
        self.gateway = "172.22.0.1"
        self.verified_bridge = "virbr-kubelab"
        self.gateway_verified = True

        self.expected_kernel_routes = [
            {
                "dst": "172.22.0.0/24",
                "type": "unicast",
                "table": "main",
                "scope": "link"
            },
            {
                "dst": "172.22.0.1",
                "type": "local",
                "table": "local",
                "scope": "host"
            },
            {
                "dst": "172.22.0.255",
                "type": "broadcast",
                "table": "local",
                "scope": "link"
            }
        ]

        self.connected_route = {
            "dst": "172.22.0.0/24",
            "dev": self.verified_bridge,
            "protocol": "kernel",
            "scope": "link",
            "prefsrc": self.gateway
        }

        self.local_route = {
            "dst": self.gateway,
            "dev": self.verified_bridge,
            "protocol": "kernel",
            "type": "local",
            "table": "local",
            "scope": "host",
            "prefsrc": self.gateway
        }

        self.broadcast_route = {
            "dst": "172.22.0.255",
            "dev": self.verified_bridge,
            "protocol": "kernel",
            "type": "broadcast",
            "table": "local",
            "scope": "link",
            "prefsrc": self.gateway
        }

        self.external_route = {
            "dst": "10.0.0.0/8",
            "dev": self.verified_bridge,
            "protocol": "kernel",
            "scope": "link",
            "prefsrc": self.gateway
        }

    def test_empty_routes(self):
        result = external_route_subnets(
            [],
            self.verified_bridge,
            self.gateway,
            self.gateway_verified,
            self.expected_kernel_routes
        )

        self.assertEqual(result, [])

    def test_ignore_routes(self):
        routes = [
            {},
            {"dst": "default"},
            {"dst": "0.0.0.0/0"}
        ]

        for route in routes:
            with self.subTest(route=route):
                result = external_route_subnets(
                    [route],
                    self.verified_bridge,
                    self.gateway,
                    self.gateway_verified,
                    self.expected_kernel_routes
                )
                self.assertEqual(result, [])

    def test_subnet_extraction(self):
        cases = [
            {"route_data": {"dst": "192.168.1.0/24"}, "expected_result": ["192.168.1.0/24"]},
            {"route_data": {"dst": "192.168.1.50"}, "expected_result": ["192.168.1.50/32"]},
            {"route_data": {"dst": "192.168.1.50/24"}, "expected_result": ["192.168.1.0/24"]}
        ]

        for case in cases:
            with self.subTest(case=case):
                result = external_route_subnets(
                    [case["route_data"]],
                    self.verified_bridge,
                    self.gateway,
                    self.gateway_verified,
                    self.expected_kernel_routes
                )
                self.assertEqual(result, case["expected_result"])

    def test_deduplication_and_ordering(self):
        cases = [
            {
                "route_data": [
                    {"dst": "192.168.1.0/24"},
                    {"dst": "192.168.1.50/24"},
                    {"dst": "192.168.1.0/24"}
                ],
                "expected_result": ["192.168.1.0/24"]   
            },
            {
                "route_data": [
                    {"dst": "192.168.1.0/24"},
                    {"dst": "10.0.0.0/8"},
                    {"dst": "172.16.0.0/16"},
                    {"dst": "10.0.0.0/8"}
                ],
                "expected_result": ["192.168.1.0/24", "10.0.0.0/8", "172.16.0.0/16"]   
            }
        ]

        for case in cases:
            with self.subTest(case=case):
                result = external_route_subnets(
                    case["route_data"],
                    self.verified_bridge,
                    self.gateway,
                    self.gateway_verified,
                    self.expected_kernel_routes
                )
         
                self.assertEqual(result, case["expected_result"]);

    def test_invalid_route_destinations(self):
        route = [
          {"dst": "999.168.1.0/24"},
          {"dst": "2001:db8::/64"},    
        ]

        for rd in route:
            with self.subTest(rd=rd), self.assertRaises(ValueError):
                external_route_subnets(
                    [rd],
                    self.verified_bridge,
                    self.gateway,
                    self.gateway_verified,
                    self.expected_kernel_routes
                )

    def test_valid_kernel_route_exemptions(self):
        cases = [
            {
                "routes": [self.connected_route],
                "expected_result": []
            },
            {
                "routes": [self.local_route],
                "expected_result": []
            },
            {
                "routes": [self.broadcast_route],
                "expected_result": []
            },
            {
                "routes": [
                    self.connected_route,
                    self.local_route,
                    self.broadcast_route
                ],
                "expected_result": []
            },
            {
                "routes": [
                    self.connected_route,
                    self.local_route,
                    self.broadcast_route,
                    self.external_route
                ],
                "expected_result": ["10.0.0.0/8"]
            }
        ]

        for case in cases:
            with self.subTest(case=case):
                self.assertEqual(external_route_subnets(
                    case["routes"],
                    self.verified_bridge,
                    self.gateway,
                    self.gateway_verified,
                    self.expected_kernel_routes
                ), case["expected_result"])

    def test_invalid_kernel_route_exemptions(self):
        cases = [
            {
                "name": "Gateway not verified",
                "route": self.connected_route,
                "gateway_verified": False,
                "expected_result": ["172.22.0.0/24"]
            },
            {
                "name": "Bridge not verified",
                "route": self.connected_route,
                "verified_bridge": None,
                "expected_result": ["172.22.0.0/24"]
            },
            {
                "name": "Incorrect protocol",
                "route": {
                    **self.connected_route,
                    "protocol": "static"
                },
                "expected_result": ["172.22.0.0/24"]
            },
            {
                "name": "Incorrect route device",
                "route": {
                    **self.connected_route,
                    "dev": "eth0",
                },
                "expected_result": ['172.22.0.0/24']
            },
            {
                "name": "Preferred source",
                "route": {
                    **self.connected_route,
                    "prefsrc": "172.22.0.2",
                },
                "expected_result": ['172.22.0.0/24']
            },
            {
                "name": "Change destination",
                "route": {
                    **self.connected_route,
                    "dst": "172.22.0.128/25",
                },
                "expected_result": ['172.22.0.128/25']
            },
            {
                "name": "Change type",
                "route": {
                    **self.connected_route,
                    "type": "blackhole",
                },
                "expected_result": ['172.22.0.0/24']
            },
            {
                "name": "Change table",
                "route": {
                    **self.connected_route,
                    "table": "100",
                },
                "expected_result": ['172.22.0.0/24']
            },
            {
                "name": "Global scope",
                "route": {
                    **self.connected_route,
                    "scope": "global",
                },
                "expected_result": ['172.22.0.0/24']
            },
            {
                "name": "Gateway present",
                "route": {
                    **self.connected_route,
                    "gateway": "172.22.0.254",
                },
                "expected_result": ['172.22.0.0/24']
            },
            {
                "name": "Nexthops present",
                "route": {
                    **self.connected_route,
                    "nexthops": []
                },
                "expected_result": ["172.22.0.0/24"]
            },
            {
                "name": "Nexthop ID present",
                "route": {
                    **self.connected_route,
                    "nhid": 1
                },
                "expected_result": ["172.22.0.0/24"]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = external_route_subnets(
                    [case["route"]],
                    case.get("verified_bridge", self.verified_bridge),
                    self.gateway,
                    case.get("gateway_verified", self.gateway_verified),
                    self.expected_kernel_routes
                )

                self.assertEqual(result, case["expected_result"])

class TestFindIPv4Subnets(unittest.TestCase):
    def test_empty_ip_definitions(self):
        self.assertEqual(find_ipv4_subnets([]), [])

    def test_ipv4_subnet_normalization(self):
        cases = [
            {
                "name": "Explicit IPv4 family",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "@address": "192.168.1.1",
                        "@prefix": "24"
                    }
                ],
                "expected": ["192.168.1.0/24"]
            },
            {
                "name": "Missing family",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1", 
                        "@prefix": "24"
                    }
                ],
                "expected": ["192.168.1.0/24"]
            },
            {
                "name": "Integer prefix",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1", 
                        "@prefix": 24
                    }
                ],
                "expected": ["192.168.1.0/24"]
            },
            {
                "name": "Dotted-decimal netmask",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1", 
                        "@netmask": "255.255.255.0"
                    }
                ],
                "expected": ["192.168.1.0/24"]
            },
            {
                "name": "Address with host bits",
                "ip_definitions": [
                    {
                        "@address": "172.22.15.123", 
                        "@prefix": "16"
                    }
                ],
                "expected": ["172.22.0.0/16"]
            },
            {
                "name": "Prefix precedence",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1", 
                        "@prefix": "24", 
                        "@netmask": "255.255.0.0"
                    }
                ],
                "expected": ["192.168.1.0/24"]
            },
            {
                "name": "Single-host subnet",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.50", 
                        "@prefix": "32"
                    }
                ],
                "expected": ["192.168.1.50/32"]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_ipv4_subnets(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_address_family_filtering(self):
        cases = [
            {
                "name": "Unknown address family",
                "ip_definitions": [
                    {
                        "@family": "unknown"
                    }
                ],
                "expected": []
            },
            {
                "name": "IPv6 only",
                "ip_definitions": [
                    {
                        "@family": "ipv6",
                        "@address": "fd00::1",
                        "@prefix": "64"
                    }
                ],
                "expected": []
            },
            {
                "name": "Mixed IPv4 and IPv6",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "@address": "192.168.1.1",
                        "@prefix": "24"
                    },
                    {
                        "@family": "ipv6",
                        "@address": "fd00::1",
                        "@prefix": "64"
                    }
                ],
                "expected": ["192.168.1.0/24"]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_ipv4_subnets(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_subnet_collection_behaviour(self):
        cases = [
            {
                "name": "Multiple IPv4 definitions",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1",
                        "@prefix": "24"
                    },
                    {
                        "@address": "10.20.0.1",
                        "@prefix": "24"
                    }
                ],
                "expected": ["192.168.1.0/24", "10.20.0.0/24"]
            },
            {
                "name": "Duplicate subnets",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1",
                        "@prefix": 24
                    },
                    {
                        "@address": "192.168.1.50",
                        "@prefix": 24
                    }
                ],
                "expected": ["192.168.1.0/24", "192.168.1.0/24"]
            },
            {
                "name": "Original order preserved",
                "ip_definitions": [
                    {
                        "@address": "172.22.0.1",
                        "@prefix":24
                    },
                    {
                        "@address": "192.168.1.1",
                        "@prefix": 24
                    },
                    {
                        "@address": "10.20.0.1",
                        "@prefix": 24
                    }
                ],
                "expected": ["172.22.0.0/24", "192.168.1.0/24", "10.20.0.0/24"]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_ipv4_subnets(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_invalid_ipv4_definitions(self):
        cases = [
            {
                "name": "Invalid IPv4 address",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.999",
                        "@prefix": 24
                    }
                ],
                "expected_exception": ValueError
            },
            {
                "name": "Invalid prefix",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1", 
                        "@prefix": "33"
                    }
                ],
                "expected_exception": ValueError
            },
            {
                "name": "Invalid netmask",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1", 
                        "@netmask": "255.0.255.0"
                    }
                ],
                "expected_exception": ValueError     
            },
            {
                "name": "IPv6 declared as IPv4",
                "ip_definitions": [
                    {
                        "@family": "ipv4", 
                        "@address": "fd00::1", 
                        "@prefix": 64
                    }
                ],
                "expected_exception": ValueError
            },
            {
                "name": "Missing address",
                "ip_definitions": [
                    {
                        "@prefix": 24
                    }
                ],
                "expected_exception": KeyError
            },
            {
                "name": "Missing prefix and netmask",
                "ip_definitions": [
                    {
                        "@address": "192.168.1.1"
                    }
                ],
                "expected_exception": KeyError
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]), self.assertRaises(case["expected_exception"]):
                find_ipv4_subnets(case["ip_definitions"])

class TestFindDhcpRanges(unittest.TestCase):
    def test_missing_and_empty_definitions(self):
        cases = [
            {
                "name": "Empty IP list",
                "ip_definitions": [],
                "expected": []
            },
            {
                "name": "Missing DHCP",
                "ip_definitions": [{}],
                "expected": []
            },
            {
                "name": "Empty DHCP",
                "ip_definitions": [
                    {"dhcp": {}}
                ],
                "expected": []
            },
            {
                "name": "None DHCP",
                "ip_definitions": [
                    {"dhcp": None}
                ],
                "expected": []
            },
            {
                "name": "Missing range",
                "ip_definitions": [{"dhcp": {"host": []}}],
                "expected": []
            },
            {
                "name": "Empty range list",
                "ip_definitions": [{"dhcp": {"range": []}}],
                "expected": []
            },
            {
                "name": "None range",
                "ip_definitions": [{"dhcp": {"range": None}}],
                "expected": []
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_ranges(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_dhcp_range_normalization(self):
        cases = [
            {
                "name": "Single DHCP range",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "dhcp": {
                            "range": {
                                "@start": "172.22.0.100",
                                "@end": "172.22.0.150"
                            }
                        }
                    }
                ],
                "expected": [
                    {
                        "start": "172.22.0.100",
                        "end": "172.22.0.150"
                    }
                ]
            },
            {
                "name": "Multiple ranges",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "dhcp": {
                            "range": [
                                {
                                    "@start": "172.22.0.100",
                                    "@end": "172.22.0.150"
                                },
                                {
                                    "@start": "172.22.0.160",
                                    "@end": "172.22.0.200"
                                }
                            ]
                        }
                    }
                ],
                "expected": [
                    {
                        "start": "172.22.0.100",
                        "end": "172.22.0.150"
                    },
                    {
                        "start": "172.22.0.160",
                        "end": "172.22.0.200"
                    }
                ]
            },
            {
                "name": "Missing family",
                "ip_definitions": [
                    {
                        "dhcp": {
                            "range": {
                                "@start": "172.22.0.100",
                                "@end": "172.22.0.150"
                            }
                        }
                    }
                ],
                "expected": [
                    {
                        "start": "172.22.0.100",
                        "end": "172.22.0.150"
                    }
                ]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_ranges(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_address_family_filtering(self):
        cases = [
            {
                "name": "IPv6 only",
                "ip_definitions": [
                    {
                        "@family": "ipv6",
                        "dhcp": {
                            "range": {
                                "@start": "fd00::100",
                                "@end": "fd00::200"
                            }
                        }
                    }
                ],
                "expected": []
            },
            {
                "name": "Unknown family",
                "ip_definitions": [
                    {
                        "@family": "unknown"
                    }
                ],
                "expected": []
            },
            {
                "name": "Mixed IPv4 and IPv6",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "dhcp": {
                            "range": [
                                {
                                    "@start": "172.22.0.100",
                                    "@end": "172.22.0.150"
                                }
                            ]
                        }
                    },
                    {
                        "@family": "ipv6",
                        "dhcp": {
                            "range": {
                                "@start": "fd00::100",
                                "@end": "fd00::200"
                            }
                        }
                    }
                ],
                "expected": [
                    {
                        'start': '172.22.0.100',
                        "end": "172.22.0.150"
                    }
                ]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_ranges(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_invalid_dhcp_range_definitions(self):
        cases = [
            {
                "name": "Missing start address",
                "ip_definitions": [
                    {
                        "dhcp": {
                            "range": {
                                "@end": "172.22.0.150"
                            }
                        }
                    }
                ],
                "expected_exception": KeyError
            },
            {
                "name": "Missing end address",
                "ip_definitions": [
                    {
                        "dhcp": {
                            "range": {
                                "@start": "172.22.0.100"
                            }
                        }
                    }
                ],
                "expected_exception": KeyError
            },
            {
                "name": "Empty range dictionary",
                "ip_definitions": [
                    {
                        "dhcp": {
                            "range": {}
                        }
                    }
                ],
                "expected_exception": KeyError
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]), self.assertRaises(case["expected_exception"]):
                find_dhcp_ranges(case["ip_definitions"])

class TestFindDhcpHosts(unittest.TestCase):

    def setUp(self):
        self.host1 = {
            "@name": "control-plane-1",
            "@mac": "52:54:00:00:00:10",
            "@ip": "172.22.0.10"
        }

        self.host2 = {
            "@name": "worker-1",
            "@mac": "52:54:00:00:00:11",
            "@ip": "172.22.0.11"
        }

        self.host3 = {
            "@name": "worker-2",
            "@mac": "52:54:00:00:00:12",
            "@ip": "172.22.0.12"
        }

        self.expected_host1 = {
            "name": "control-plane-1",
            "mac": "52:54:00:00:00:10",
            "ip": "172.22.0.10"
        }

        self.expected_host2 = {
            "name": "worker-1",
            "mac": "52:54:00:00:00:11",
            "ip": "172.22.0.11"
        }

        self.expected_host3 = {
            "name": "worker-2",
            "mac": "52:54:00:00:00:12",
            "ip": "172.22.0.12"
        }

    def test_missing_and_empty_definitions(self):
        cases = [
            {
                "name": "Empty IP list",
                "ip_definitions": []
            },
            {
                "name": "Missing DHCP",
                "ip_definitions": [{}]
            },
            {
                "name": "Empty DHCP",
                "ip_definitions": [{"dhcp": {}}]
            },
            {
                "name": "None DHCP",
                "ip_definitions": [{"dhcp": None}]
            },
            {
                "name": "Missing host",
                "ip_definitions": [
                    {"dhcp": {"range": []}}
                ]
            },
            {
                "name": "Empty host list",
                "ip_definitions": [
                    {"dhcp": {"host": []}}
                ]
            },
            {
                "name": "None host",
                "ip_definitions": [
                    {"dhcp": {"host": None}}
                ]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_hosts(case["ip_definitions"])
                self.assertEqual(result, [])

    def test_dhcp_host_normalization(self):
        cases = [
            {
                "name": "Single DHCP host",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "dhcp": {"host": self.host1}
                    }
                ],
                "expected": [self.expected_host1]
            },
            {
                "name": "Multiple DHCP hosts",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "dhcp": {
                            "host": [self.host1, self.host2]
                        }
                    }
                ],
                "expected": [
                    self.expected_host1,
                    self.expected_host2
                ]
            },
            {
                "name": "Missing family",
                "ip_definitions": [
                    {"dhcp": {"host": self.host1}}
                ],
                "expected": [self.expected_host1]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_hosts(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_address_family_filtering(self):
        ipv6_definition = {
            "@family": "ipv6",
            "dhcp": {
                "host": {
                    "@name": "ipv6-host",
                    "@id": "00:01:00:01:12:34:56:78",
                    "@ip": "fd00::10"
                }
            }
        }

        cases = [
            {
                "name": "IPv6 only",
                "ip_definitions": [ipv6_definition],
                "expected": []
            },
            {
                "name": "Mixed IPv4 and IPv6",
                "ip_definitions": [
                    {
                        "@family": "ipv4",
                        "dhcp": {"host": self.host1}
                    },
                    ipv6_definition
                ],
                "expected": [self.expected_host1]
            },
            {
                "name": "Unknown family",
                "ip_definitions": [
                    {"@family": "unknown"}
                ],
                "expected": []
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_hosts(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_dhcp_host_collection_behaviour(self):
        cases = [
            {
                "name": "Multiple IP definitions",
                "ip_definitions": [
                    {"dhcp": {"host": self.host1}},
                    {"dhcp": {"host": self.host2}}
                ],
                "expected": [
                    self.expected_host1,
                    self.expected_host2
                ]
            },
            {
                "name": "Duplicate hosts",
                "ip_definitions": [
                    {
                        "dhcp": {
                            "host": [self.host1, self.host1]
                        }
                    }
                ],
                "expected": [
                    self.expected_host1,
                    self.expected_host1
                ]
            },
            {
                "name": "Original order preserved",
                "ip_definitions": [
                    {
                        "dhcp": {
                            "host": [
                                self.host3,
                                self.host1,
                                self.host2
                            ]
                        }
                    }
                ],
                "expected": [
                    self.expected_host3,
                    self.expected_host1,
                    self.expected_host2
                ]
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                result = find_dhcp_hosts(case["ip_definitions"])
                self.assertEqual(result, case["expected"])

    def test_missing_host_attributes(self):
        cases = [
            {
                "name": "Missing name",
                "host": {
                    "@mac": "52:54:00:00:00:10",
                    "@ip": "172.22.0.10"
                },
                "expected": {
                    **self.expected_host1,
                    "name": None
                }
            },
            {
                "name": "Missing MAC address",
                "host": {
                    "@name": "control-plane-1",
                    "@ip": "172.22.0.10"
                },
                "expected": {
                    **self.expected_host1,
                    "mac": None
                }
            },
            {
                "name": "Missing IP address",
                "host": {
                    "@name": "control-plane-1",
                    "@mac": "52:54:00:00:00:10"
                },
                "expected": {
                    **self.expected_host1,
                    "ip": None
                }
            },
            {
                "name": "Empty host dictionary",
                "host": {},
                "expected": {
                    "name": None,
                    "mac": None,
                    "ip": None
                }
            }
        ]

        for case in cases:
            with self.subTest(name=case["name"]):
                ip_definitions = [
                    {"dhcp": {"host": case["host"]}}
                ]

                result = find_dhcp_hosts(ip_definitions)
                self.assertEqual(result, [case["expected"]])

    def test_mac_address_normalization(self):
        ip_definitions = [
            {
                "dhcp": {
                    "host": {
                        **self.host1,
                        "@mac": "52:54:00:AB:CD:EF"
                    }
                }
            }
        ]

        expected = [
            {
                **self.expected_host1,
                "mac": "52:54:00:ab:cd:ef"
            }
        ]

        result = find_dhcp_hosts(ip_definitions)

        self.assertEqual(result, expected)

class TestIndexDhcpHosts(unittest.TestCase):

    def setUp(self):
        self.control_plane = {
            "name": "control-plane-1",
            "mac": "52:54:00:00:00:10",
            "ip": "172.22.0.10"
        }

        self.worker = {
            "name": "worker-1",
            "mac": "52:54:00:00:00:11",
            "ip": "172.22.0.11"
        }

    def test_empty_hosts(self):
        self.assertEqual(index_dhcp_hosts([]), {})

    def test_multiple_hosts(self):
        hosts = [self.control_plane, self.worker]

        expected = {
            self.control_plane["mac"]: self.control_plane,
            self.worker["mac"]: self.worker
        }

        self.assertEqual(index_dhcp_hosts(hosts), expected)

    def test_uppercase_mac(self):
        host = {
            **self.worker,
            "mac": "52:54:AB:CD:EF:11"
        }

        expected = {
            "52:54:ab:cd:ef:11": {
                **host,
                "mac": "52:54:ab:cd:ef:11"
            }
        }

        self.assertEqual(index_dhcp_hosts([host]), expected)

    def test_duplicate_mac(self):
        hosts = [
            self.worker,
            {
                **self.worker,
                "name": "worker-2",
                "ip": "172.22.0.12"
            }
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate"):
            index_dhcp_hosts(hosts)

    def test_duplicate_mac_different_case(self):
        hosts = [
            {
                **self.worker,
                "mac": "52:54:AB:CD:EF:11"
            },
            {
                **self.control_plane,
                "mac": "52:54:ab:cd:ef:11"
            }
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate"):
            index_dhcp_hosts(hosts)

    def test_missing_mac(self):
        host = {
            "name": "worker-1",
            "ip": "172.22.0.11"
        }

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            index_dhcp_hosts([host])

    def test_null_mac(self):
        host = {**self.worker, "mac": None}

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            index_dhcp_hosts([host])

    def test_empty_mac(self):
        host = {**self.worker, "mac": ""}

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            index_dhcp_hosts([host])

    def test_whitespace_mac(self):
        host = {**self.worker, "mac": "   "}

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            index_dhcp_hosts([host])

    def test_non_string_mac(self):
        host = {**self.worker, "mac": 12345}

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            index_dhcp_hosts([host])

    def test_input_remains_unchanged(self):
        hosts = [
            {
                **self.worker,
                "mac": "52:54:AB:CD:EF:11"
            }
        ]

        original = deepcopy(hosts)

        result = index_dhcp_hosts(hosts)

        self.assertEqual(hosts, original)

        result["52:54:ab:cd:ef:11"]["ip"] = "172.22.0.99"

        self.assertEqual(hosts, original)

    def test_malformed_mac_addresses(self):
        addresses = [
            "invalid-mac",
            "52:54:00:00:00",
            "52:54:00:00:00:11:22",
            "52:54:00:00:00:GG",
            "52-54-00-00-00-11",
            " 52:54:00:00:00:11",
            "52:54:00:00:00:11 "
        ]

        for mac in addresses:
            with self.subTest(mac=mac):
                host = {**self.worker, "mac": mac}

                with self.assertRaisesRegex(
                    ValueError,
                    "missing or invalid MAC address"
                ):
                    index_dhcp_hosts([host])

    def test_invalid_unicast_mac_addresses(self):
        addresses = [
            "00:00:00:00:00:00",
            "01:00:5e:00:00:01",
            "33:33:00:00:00:01",
            "ff:ff:ff:ff:ff:ff"
        ]

        for mac in addresses:
            with self.subTest(mac=mac):
                host = {**self.worker, "mac": mac}

                with self.assertRaisesRegex(
                    ValueError,
                    "Invalid unicast DHCP host MAC address"
                ):
                    index_dhcp_hosts([host])

    def test_valid_unicast_mac_addresses(self):
        addresses = [
            "02:00:00:00:00:01",
            "00:11:22:33:44:55",
            "52:54:00:00:00:11"
        ]

        for mac in addresses:
            with self.subTest(mac=mac):
                host = {**self.worker, "mac": mac}

                self.assertEqual(
                    index_dhcp_hosts([host]),
                    {mac: host}
                )

class TestPlanDhcpHostChanges(unittest.TestCase):

    def setUp(self):
        self.control_plane = {
            "name": "control-plane-1",
            "mac": "52:54:00:00:00:10",
            "ip": "172.22.0.10"
        }

        self.worker = {
            "name": "worker-1",
            "mac": "52:54:00:00:00:11",
            "ip": "172.22.0.11"
        }

    def test_empty_configuration(self):
        self.assertEqual(
            plan_dhcp_host_changes([], []),
            {"add": [], "modify": [], "delete": []}
        )

    def test_identical_configuration(self):
        hosts = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(hosts, hosts),
            {"add": [], "modify": [], "delete": []}
        )

    def test_reordered_reservations(self):
        actual = [self.worker, self.control_plane]
        desired = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {"add": [], "modify": [], "delete": []}
        )

    def test_missing_reservation(self):
        actual = [self.control_plane]
        desired = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {"add": [self.worker], "modify": [], "delete": []}
        )

    def test_unexpected_reservation(self):
        actual = [self.control_plane, self.worker]
        desired = [self.control_plane]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {"add": [], "modify": [], "delete": [self.worker]}
        )

    def test_incorrect_ip(self):
        actual = [
            self.control_plane,
            {**self.worker, "ip": "172.22.0.50"}
        ]

        desired = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {"add": [], "modify": [self.worker], "delete": []}
        )

    def test_incorrect_hostname(self):
        actual = [
            self.control_plane,
            {**self.worker, "name": "unexpected-worker"}
        ]

        desired = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {"add": [], "modify": [self.worker], "delete": []}
        )

    def test_changed_mac(self):
        old_worker = {
            **self.worker,
            "mac": "52:54:00:00:00:99"
        }

        actual = [self.control_plane, old_worker]
        desired = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {
                "add": [self.worker],
                "modify": [],
                "delete": [old_worker]
            }
        )

    def test_mac_case_difference(self):
        actual = [
            {**self.worker, "mac": "52:54:AB:CD:EF:11"}
        ]

        desired = [
            {**self.worker, "mac": "52:54:ab:cd:ef:11"}
        ]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {"add": [], "modify": [], "delete": []}
        )

    def test_combined_changes(self):
        unexpected_host = {
            "name": "unexpected-worker",
            "mac": "52:54:00:00:00:99",
            "ip": "172.22.0.99"
        }

        actual = [
            {**self.control_plane, "ip": "172.22.0.50"},
            unexpected_host
        ]

        desired = [self.control_plane, self.worker]

        self.assertEqual(
            plan_dhcp_host_changes(actual, desired),
            {
                "add": [self.worker],
                "modify": [self.control_plane],
                "delete": [unexpected_host]
            }
        )

    def test_duplicate_actual_mac(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            plan_dhcp_host_changes(
                [self.worker, self.worker],
                [self.worker]
            )

    def test_duplicate_desired_mac(self):
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            plan_dhcp_host_changes(
                [self.worker],
                [self.worker, self.worker]
            )

    def test_missing_actual_mac(self):
        actual = [{**self.worker, "mac": None}]

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            plan_dhcp_host_changes(actual, [self.worker])

    def test_missing_desired_mac(self):
        desired = [{**self.worker, "mac": None}]

        with self.assertRaisesRegex(ValueError, "missing or invalid"):
            plan_dhcp_host_changes([self.worker], desired)

    def test_inputs_remain_unchanged(self):
        actual = [{**self.worker, "ip": "172.22.0.50"}]
        desired = [self.worker]

        original_actual = deepcopy(actual)
        original_desired = deepcopy(desired)

        changes = plan_dhcp_host_changes(actual, desired)

        self.assertEqual(actual, original_actual)
        self.assertEqual(desired, original_desired)

        changes["modify"][0]["ip"] = "172.22.0.99"

        self.assertEqual(actual, original_actual)
        self.assertEqual(desired, original_desired)

    def test_duplicate_actual_hostname(self):
        actual = [
            self.control_plane,
            {**self.worker, "name": self.control_plane["name"]}
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host name"):
            plan_dhcp_host_changes(
                actual,
                [self.control_plane, self.worker]
            )

    def test_duplicate_desired_hostname(self):
        desired = [
            self.control_plane,
            {**self.worker, "name": self.control_plane["name"]}
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host name"):
            plan_dhcp_host_changes(
                [self.control_plane, self.worker],
                desired
            )

    def test_hostname_swap(self):
        actual = [self.control_plane, self.worker]

        desired = [
            {**self.control_plane, "name": self.worker["name"]},
            {**self.worker, "name": self.control_plane["name"]}
        ]

        with self.assertRaisesRegex(ValueError, "currently reserved"):
            plan_dhcp_host_changes(actual, desired)

    def test_dependent_hostname_change(self):
        actual = [self.control_plane, self.worker]

        desired = [
            {**self.control_plane, "name": self.worker["name"]},
            {**self.worker, "name": "worker-2"}
        ]

        with self.assertRaisesRegex(ValueError, "currently reserved"):
            plan_dhcp_host_changes(actual, desired)

    def test_modify_reusing_deleted_reservation_hostname(self):
        actual = [self.control_plane, self.worker]

        modified_worker = {
            **self.worker,
            "name": self.control_plane["name"]
        }

        self.assertEqual(
            plan_dhcp_host_changes(actual, [modified_worker]),
            {
                "add": [],
                "modify": [modified_worker],
                "delete": [self.control_plane]
            }
        )

    def test_add_using_hostname_of_retained_reservation(self):
        actual = [self.worker]

        desired = [
            {**self.worker, "name": "worker-2"},
            {**self.control_plane, "name": "WORKER-1."}
        ]

        with self.assertRaisesRegex(ValueError, "currently reserved"):
            plan_dhcp_host_changes(actual, desired)

class TestIndexDhcpHostIps(unittest.TestCase):

    def setUp(self):
        self.control_plane = {
            "name": "control-plane-1",
            "mac": "52:54:00:00:00:10",
            "ip": "172.22.0.10"
        }

        self.worker = {
            "name": "worker-1",
            "mac": "52:54:00:00:00:11",
            "ip": "172.22.0.11"
        }

    def test_empty_hosts(self):
        self.assertEqual(index_dhcp_host_ips([]), {})

    def test_multiple_hosts(self):
        hosts = [self.control_plane, self.worker]

        expected = {
            "172.22.0.10": "52:54:00:00:00:10",
            "172.22.0.11": "52:54:00:00:00:11"
        }

        self.assertEqual(index_dhcp_host_ips(hosts), expected)

    def test_uppercase_mac(self):
        host = {
            **self.worker,
            "mac": "52:54:AB:CD:EF:11"
        }

        self.assertEqual(
            index_dhcp_host_ips([host]),
            {"172.22.0.11": "52:54:ab:cd:ef:11"}
        )

    def test_duplicate_ip(self):
        hosts = [
            self.control_plane,
            {
                **self.worker,
                "ip": self.control_plane["ip"]
            }
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host IP"):
            index_dhcp_host_ips(hosts)

    def test_missing_ip(self):
        host = {
            "name": "worker-1",
            "mac": self.worker["mac"]
        }

        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            index_dhcp_host_ips([host])

    def test_null_ip(self):
        host = {**self.worker, "ip": None}

        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            index_dhcp_host_ips([host])

    def test_non_string_ip(self):
        host = {**self.worker, "ip": 12345}

        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            index_dhcp_host_ips([host])

    def test_invalid_ipv4_addresses(self):
        addresses = [
            "",
            " ",
            "invalid",
            "172.22.0.256",
            "172.22.0.11/24",
            "2001:db8::1"
        ]

        for ip in addresses:
            with self.subTest(ip=ip):
                host = {**self.worker, "ip": ip}

                with self.assertRaisesRegex(
                    ValueError,
                    "Invalid DHCP host IP"
                ):
                    index_dhcp_host_ips([host])

    def test_duplicate_mac(self):
        hosts = [
            self.worker,
            {**self.worker, "ip": "172.22.0.12"}
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host MAC"):
            index_dhcp_host_ips(hosts)

    def test_input_remains_unchanged(self):
        hosts = [self.control_plane, self.worker]
        original = deepcopy(hosts)

        index_dhcp_host_ips(hosts)

        self.assertEqual(hosts, original)

    def test_duplicate_actual_ip(self):
        actual = [
            self.control_plane,
            {**self.worker, "ip": self.control_plane["ip"]}
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host IP"):
            plan_dhcp_host_changes(
                actual,
                [self.control_plane, self.worker]
            )

    def test_duplicate_desired_ip(self):
        desired = [
            self.control_plane,
            {**self.worker, "ip": self.control_plane["ip"]}
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host IP"):
            plan_dhcp_host_changes(
                [self.control_plane, self.worker],
                desired
            )

    def test_ip_swap(self):
        actual = [self.control_plane, self.worker]

        desired = [
            {**self.control_plane, "ip": self.worker["ip"]},
            {**self.worker, "ip": self.control_plane["ip"]}
        ]

        with self.assertRaisesRegex(ValueError, "currently reserved"):
            plan_dhcp_host_changes(actual, desired)

    def test_dependent_ip_change(self):
        actual = [self.control_plane, self.worker]

        desired = [
            {**self.control_plane, "ip": self.worker["ip"]},
            {**self.worker, "ip": "172.22.0.50"}
        ]

        with self.assertRaisesRegex(ValueError, "currently reserved"):
            plan_dhcp_host_changes(actual, desired)

    def test_modify_reusing_deleted_reservation_ip(self):
        actual = [self.control_plane, self.worker]

        modified_worker = {
            **self.worker,
            "ip": self.control_plane["ip"]
        }

        self.assertEqual(
            plan_dhcp_host_changes(actual, [modified_worker]),
            {
                "add": [],
                "modify": [modified_worker],
                "delete": [self.control_plane]
            }
        )

    def test_add_using_ip_of_retained_reservation(self):
        actual = [self.worker]

        desired = [
            {**self.worker, "ip": "172.22.0.50"},
            {**self.control_plane, "ip": self.worker["ip"]}
        ]

        with self.assertRaisesRegex(ValueError, "currently reserved"):
            plan_dhcp_host_changes(actual, desired)


class TestIndexDhcpHostNames(unittest.TestCase):

    def setUp(self):
        self.control_plane = {
            "name": "control-plane-1",
            "mac": "52:54:00:00:00:10",
            "ip": "172.22.0.10"
        }

        self.worker = {
            "name": "worker-1",
            "mac": "52:54:00:00:00:11",
            "ip": "172.22.0.11"
        }

    def test_empty_hosts(self):
        self.assertEqual(index_dhcp_host_names([]), {})

    def test_multiple_hosts(self):
        self.assertEqual(
            index_dhcp_host_names([self.control_plane, self.worker]),
            {
                "control-plane-1": self.control_plane["mac"],
                "worker-1": self.worker["mac"]
            }
        )

    def test_hostname_normalization(self):
        for name in ("worker-1", "WORKER-1", "worker-1."):
            with self.subTest(name=name):
                host = {**self.worker, "name": name}

                self.assertEqual(
                    index_dhcp_host_names([host]),
                    {"worker-1": self.worker["mac"]}
                )

    def test_duplicate_hostnames(self):
        for name in ("worker-1", "WORKER-1", "worker-1."):
            with self.subTest(name=name):
                hosts = [
                    self.worker,
                    {**self.control_plane, "name": name}
                ]

                with self.assertRaisesRegex(
                    ValueError,
                    "Duplicate DHCP host name"
                ):
                    index_dhcp_host_names(hosts)

    def test_missing_hostname(self):
        host = {
            "mac": self.worker["mac"],
            "ip": self.worker["ip"]
        }

        with self.assertRaisesRegex(ValueError, "Missing or invalid"):
            index_dhcp_host_names([host])

    def test_invalid_hostnames(self):
        names = [
            None,
            123,
            "",
            " ",
            " worker-1",
            "worker-1 ",
            ".",
            "..."
        ]

        for name in names:
            with self.subTest(name=name):
                host = {**self.worker, "name": name}

                with self.assertRaisesRegex(ValueError, "invalid|Invalid"):
                    index_dhcp_host_names([host])

    def test_duplicate_mac(self):
        hosts = [
            self.worker,
            {**self.worker, "name": "worker-2"}
        ]

        with self.assertRaisesRegex(ValueError, "Duplicate DHCP host MAC"):
            index_dhcp_host_names(hosts)

    def test_inputs_remain_unchanged(self):
        hosts = [{**self.worker, "name": "WORKER-1."}]
        original = deepcopy(hosts)

        index_dhcp_host_names(hosts)

        self.assertEqual(hosts, original)

if __name__ == "__main__":
    unittest.main()
