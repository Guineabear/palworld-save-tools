import unittest
from pathlib import Path

from palworld_save_tools.gvas import GvasFile
from palworld_save_tools.palsav import compress_gvas_to_sav, decompress_sav_to_gvas
from palworld_save_tools.paltypes import PALWORLD_CUSTOM_PROPERTIES, PALWORLD_TYPE_HINTS


FIXTURE_ROOT = Path(__file__).parents[1] / ".local-fixtures" / "v1.0"


class TestPalworld10(unittest.TestCase):
    @unittest.skipUnless(
        (FIXTURE_ROOT / "GlobalPalStorage.sav").exists(),
        "local Palworld 1.0 fixture is not available",
    )
    def test_global_pal_storage_oodle_parse_and_zlib_roundtrip(self):
        source = (FIXTURE_ROOT / "GlobalPalStorage.sav").read_bytes()
        self.assertEqual(source[8:11], b"PlM")

        raw_gvas, save_type = decompress_sav_to_gvas(source)
        self.assertEqual(save_type, 0x31)
        self.assertEqual(raw_gvas[:4], b"GVAS")

        parsed = GvasFile.read(
            raw_gvas, PALWORLD_TYPE_HINTS, PALWORLD_CUSTOM_PROPERTIES
        )
        self.assertEqual(
            parsed.header.save_game_class_name,
            "/Script/Pal.PalGlobalPalStorageSaveGame",
        )
        self.assertIn("SaveParameterArray", parsed.properties)

        rewritten_gvas = parsed.write(PALWORLD_CUSTOM_PROPERTIES)
        rewritten_save = compress_gvas_to_sav(rewritten_gvas, 0x32, zlib=True)
        self.assertEqual(rewritten_save[8:11], b"PlZ")
        roundtrip_gvas, roundtrip_type = decompress_sav_to_gvas(rewritten_save)
        self.assertEqual(roundtrip_type, 0x32)
        self.assertEqual(roundtrip_gvas, rewritten_gvas)

    @unittest.skipUnless(
        (FIXTURE_ROOT / "LocalData.sav").exists(),
        "local Palworld 1.0 fixture is not available",
    )
    def test_local_data_oodle_decompression(self):
        source = (FIXTURE_ROOT / "LocalData.sav").read_bytes()
        self.assertEqual(source[8:11], b"PlM")
        raw_gvas, save_type = decompress_sav_to_gvas(source)
        self.assertEqual(save_type, 0x31)
        self.assertEqual(raw_gvas[:4], b"GVAS")


if __name__ == "__main__":
    unittest.main()
