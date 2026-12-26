# Polish StylesMod dialog.tlk

This branch contains a Polish build of the StylesMod talk table for Jade Empire.

- `translations.json`: Polish translations for all 302 non-empty entries added by the mod.
- `build_polish_dialog.py`: reproducible TLK V4.0 builder and verification script.
- Output: `dialog.tlk`, language ID 5, 131052 entries.

The builder preserves all 130741 entries from the original Polish TLK byte-for-byte, then appends the 311 mod-added entries using the English StylesMod sound IDs and Polish UTF-8 translations. Nine intentionally empty entries remain empty.

The GitHub Actions workflow publishes the finished binary as an artifact named `Polish-StylesMod-dialog-tlk`.
