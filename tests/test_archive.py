import unittest
import uuid

from parameterized import parameterized

from palworld_save_tools.archive import UUID, FArchiveReader, FArchiveWriter


class TestArchive(unittest.TestCase):
    @parameterized.expand(
        [
            (1.0, 1.0, 1.0),
            (0.0, 0.0, 0.0),
            (-1.0, -1.0, -1.0),
            (0.0, 0.0, 1.0),
            (0.0, 1.0, 0.0),
            (1.0, 0.0, 0.0),
            (0.0, 0.0, -1.0),
            (0.0, -1.0, 0.0),
            (-107929.0, -1815, 682),
            (107929, 1815, 682),
            (107929, -1815, -682),
            (-107929, 1815, -682),
            (12345678.0, -12345678.0, 12345678.0),
            (-12345678.0, 12345678.0, -12345678.0),
            (12345678.0, 12345678.0, -12345678.0),
            (-12345678.0, -12345678.0, 12345678.0),
        ]
    )
    def test_packed_vector_roundtrip(self, x, y, z):
        writer = FArchiveWriter()
        writer.packed_vector(1, x, y, z)
        reader = FArchiveReader(writer.bytes())
        x_e, y_e, z_e = reader.packed_vector(1)
        self.assertEqual(x, x_e)
        self.assertEqual(y, y_e)
        self.assertEqual(z, z_e)

    @parameterized.expand(
        [
            ("Int64Property", -9223372036854775808),
            ("Int64Property", 9223372036854775807),
            ("UInt64Property", 18446744073709551615),
        ]
    )
    def test_64_bit_map_value_roundtrip(self, property_type, expected):
        writer = FArchiveWriter()
        writer.prop_value(property_type, None, expected)
        reader = FArchiveReader(writer.bytes())
        actual = reader.prop_value(property_type, None, ".TestMap.Value")
        self.assertEqual(expected, actual)

    def test_guid_set_property_roundtrip(self):
        expected_values = [
            UUID.from_str("c1b41f12-90d3-491f-be71-b34e8e0deb5a"),
            UUID.from_str("d2c52023-a1e4-4a20-cf82-c45f9f1efc6b"),
        ]
        properties = {
            "GuidSet": {
                "type": "SetProperty",
                "set_type": "StructProperty",
                "set_struct_type": "Guid",
                "removed_count": 0,
                "id": None,
                "value": {"values": expected_values},
            }
        }

        writer = FArchiveWriter()
        writer.properties(properties)
        encoded = writer.bytes()
        reader = FArchiveReader(encoded)
        decoded = reader.properties_until_end()

        self.assertEqual("Guid", decoded["GuidSet"]["set_struct_type"])
        self.assertEqual(expected_values, decoded["GuidSet"]["value"]["values"])
        rewritten = FArchiveWriter()
        rewritten.properties(decoded)
        self.assertEqual(encoded, rewritten.bytes())

    def test_set_property_preserves_removed_values(self):
        properties = {
            "NameSet": {
                "type": "SetProperty",
                "set_type": "NameProperty",
                "set_struct_type": None,
                "removed_count": 1,
                "id": None,
                "value": {
                    "removed_values": ["Removed"],
                    "values": ["Current"],
                },
            }
        }

        writer = FArchiveWriter()
        writer.properties(properties)
        encoded = writer.bytes()
        decoded = FArchiveReader(encoded).properties_until_end()

        self.assertEqual(
            ["Removed"], decoded["NameSet"]["value"]["removed_values"]
        )
        self.assertEqual(1, decoded["NameSet"]["removed_count"])
        rewritten = FArchiveWriter()
        rewritten.properties(decoded)
        self.assertEqual(encoded, rewritten.bytes())

    def test_invalid_set_payload_cannot_consume_the_next_property(self):
        payload = b"\x01\x00\x00\x00\x00\x00\x00\x00"
        sentinel = b"next-property"
        writer = FArchiveWriter()
        writer.fstring("StructProperty")
        writer.optional_guid(None)
        writer.write(payload)
        writer.write(sentinel)
        reader = FArchiveReader(writer.bytes())

        with self.assertRaisesRegex(Exception, "Unable to decode SetProperty"):
            reader.property("SetProperty", len(payload), ".InvalidSet")

        self.assertEqual(sentinel, reader.read(len(sentinel)))

    @parameterized.expand(
        [
            ("NameProperty", ["Alpha", "Beta"]),
            ("EnumProperty", ["Type::Alpha", "Type::Beta"]),
            ("IntProperty", [-42, 80]),
            ("FixedPoint64Property", [-42, 80]),
            ("UInt16Property", [0, 65535]),
            ("UInt32Property", [0, 4294967295]),
            ("Int64Property", [-9223372036854775808, 9223372036854775807]),
            ("UInt64Property", [0, 18446744073709551615]),
            ("FloatProperty", [1.5, -2.25]),
            ("ByteProperty", [0, 255]),
            ("BoolProperty", [False, True]),
            ("StrProperty", ["first", "second"]),
            (
                "Guid",
                [
                    UUID.from_str("e3d63134-b2f5-4b31-d093-d560a02f0d7c"),
                    UUID.from_str("f4e74245-c306-4c42-e1a4-e671b1301e8d"),
                ],
            ),
        ]
    )
    def test_primitive_set_property_roundtrip(self, set_type, expected_values):
        properties = {
            "PrimitiveSet": {
                "type": "SetProperty",
                "set_type": set_type,
                "set_struct_type": None,
                "removed_count": 0,
                "id": None,
                "value": {"values": expected_values},
            }
        }

        writer = FArchiveWriter()
        writer.properties(properties)
        encoded = writer.bytes()
        decoded = FArchiveReader(encoded).properties_until_end()

        self.assertEqual(
            expected_values, decoded["PrimitiveSet"]["value"]["values"]
        )
        rewritten = FArchiveWriter()
        rewritten.properties(decoded)
        self.assertEqual(encoded, rewritten.bytes())

    def test_struct_set_property_keeps_legacy_property_bag_shape(self):
        properties = {
            "StructSet": {
                "type": "SetProperty",
                "set_type": "StructProperty",
                "set_struct_type": "StructProperty",
                "removed_count": 0,
                "id": None,
                "value": {
                    "values": [
                        {
                            "Count": {
                                "type": "IntProperty",
                                "id": None,
                                "value": 3,
                            }
                        }
                    ]
                },
            }
        }

        writer = FArchiveWriter()
        writer.properties(properties)
        encoded = writer.bytes()
        decoded = FArchiveReader(
            encoded, {".StructSet.Element": "StructProperty"}
        ).properties_until_end()

        self.assertEqual(
            3,
            decoded["StructSet"]["value"]["values"][0]["Count"]["value"],
        )
        rewritten = FArchiveWriter()
        rewritten.properties(decoded)
        self.assertEqual(encoded, rewritten.bytes())

    def test_uuid_wrapper_matches_stdlib(self):
        test_uuid = "c1b41f12-90d3-491f-be71-b34e8e0deb5a"
        expected = uuid.UUID(test_uuid)
        b = expected.bytes
        ue_bytes = bytes(
            [
                b[0x3],
                b[0x2],
                b[0x1],
                b[0x0],
                b[0x7],
                b[0x6],
                b[0x5],
                b[0x4],
                b[0xB],
                b[0xA],
                b[0x9],
                b[0x8],
                b[0xF],
                b[0xE],
                b[0xD],
                b[0xC],
            ]
        )
        wrapper = UUID(ue_bytes)
        self.assertEqual(str(expected), str(wrapper))

    def test_uuid_wrapper_can_be_used_as_dict_key(self):
        test_uuid = "c1b41f12-90d3-491f-be71-b34e8e0deb5a"
        wrapper = UUID.from_str(test_uuid)
        d = {wrapper: "test"}
        self.assertEqual("test", d[wrapper])

    def test_uuid_wrapper_can_be_used_as_set_member(self):
        test_uuid = "c1b41f12-90d3-491f-be71-b34e8e0deb5a"
        wrapper = UUID.from_str(test_uuid)
        s = {wrapper}
        self.assertEqual(1, len(s))
        self.assertTrue(wrapper in s)

    def test_uuid_wrapper_equality(self):
        test_uuid = "c1b41f12-90d3-491f-be71-b34e8e0deb5a"
        wrapper = UUID.from_str(test_uuid)
        wrapper2 = UUID.from_str(test_uuid)
        self.assertEqual(wrapper, wrapper2)

    def test_uuid_wrapper_inequality(self):
        test_uuid = "c1b41f12-90d3-491f-be71-b34e8e0deb5a"
        wrapper = UUID.from_str(test_uuid)
        wrapper2 = UUID.from_str("c1b41f12-90d3-491f-be71-b34e8e0deb5b")
        self.assertNotEqual(wrapper, wrapper2)

    def test_uuid_wrapper_hash(self):
        test_uuid = "c1b41f12-90d3-491f-be71-b34e8e0deb5a"
        wrapper = UUID.from_str(test_uuid)
        wrapper2 = UUID.from_str(test_uuid)
        self.assertEqual(hash(wrapper), hash(wrapper2))
