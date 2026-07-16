import unittest

from palworld_save_tools.archive import FArchiveReader, UUID
from palworld_save_tools.rawdata.group import decode_bytes, encode_bytes


ZERO_UUID = UUID.from_str("00000000-0000-0000-0000-000000000000")
PLAYER_UUID = UUID.from_str("11111111-1111-1111-1111-111111111111")


class TestGroupV2(unittest.TestCase):
    def assert_roundtrip(self, group):
        encoded = encode_bytes(group)
        decoded = decode_bytes(
            FArchiveReader(b""), encoded, group["group_type"]
        )
        self.assertEqual(encode_bytes(decoded), encoded)
        return decoded

    def guild(self):
        return {
            "group_type": "EPalGroupType::Guild",
            "group_id": ZERO_UUID,
            "group_name": "Test",
            "individual_character_handle_ids": [],
            "org_type": 0,
            "leading_bytes": [0] * 4,
            "base_ids": [],
            "unknown_1": 0,
            "base_camp_level": 1,
            "map_object_instance_ids_base_camp_points": [],
            "guild_name": "Guild",
            "last_guild_name_modifier_player_uid": ZERO_UUID,
            "guild_markers": [],
            "admin_player_uid": PLAYER_UUID,
            "trailing_bytes": [0] * 4,
        }

    def test_pre_role_guild_roundtrip(self):
        guild = self.guild()
        guild["players"] = [
            {
                "player_uid": PLAYER_UUID,
                "player_info": {
                    "last_online_real_time": 1,
                    "player_name": "Player",
                },
            }
        ]
        decoded = self.assert_roundtrip(guild)
        self.assertNotIn("role_permissions", decoded)

    def test_role_enabled_guild_roundtrip(self):
        guild = self.guild()
        guild.update(
            {
                "guild_chest_allowed_roles": [0, 1],
                "unknown_i32": 7,
                "players": [
                    {
                        "player_uid": PLAYER_UUID,
                        "player_info": {
                            "last_online_real_time": 2,
                            "player_name": "Admin",
                        },
                        "role": 1,
                    }
                ],
                "role_permissions": [
                    {"role": 1, "permissions": [0, 2, 4]}
                ],
            }
        )
        decoded = self.assert_roundtrip(guild)
        self.assertEqual(
            decoded["role_permissions"][0]["permissions"], [0, 2, 4]
        )

    def test_independent_guild_roundtrip(self):
        group = {
            "group_type": "EPalGroupType::IndependentGuild",
            "group_id": ZERO_UUID,
            "group_name": "Test",
            "individual_character_handle_ids": [],
            "org_type": 0,
            "base_camp_level": 3,
            "map_object_instance_ids_base_camp_points": [ZERO_UUID],
            "guild_name": "Independent",
            "player_uid": PLAYER_UUID,
            "guild_name_2": "Independent 2",
            "player_info": {
                "last_online_real_time": 3,
                "player_name": "Solo",
            },
        }
        decoded = self.assert_roundtrip(group)
        self.assertEqual(decoded["base_camp_level"], 3)


if __name__ == "__main__":
    unittest.main()
