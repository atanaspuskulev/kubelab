import unittest

from roles.virtualization.filter_plugins.network import (
    external_interface_subnets,
    verify_gateway_address,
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

if __name__ == "__main__":
    unittest.main()
