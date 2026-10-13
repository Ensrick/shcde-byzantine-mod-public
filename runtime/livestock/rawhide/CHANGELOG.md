# Byzantine Rawhide

## 0.1.2 (2026-10-13)

- Leave the temporary count blank while the local player ID is invalid. This avoids indexing player resources with a transient -1 ID during startup or teardown.

## 0.1.1 (2026-10-13)

- Move the temporary Hide count into the free 70-pixel space right of Flour. The 0.1.0 position overlapped Flour's native count in the installed XAML geometry.
- Keep the experimental nine-icon preview separate from the installed UI until the author reviews it.

## 0.1.0 (2026-10-11)

- Use the game's saved `STORED_COW_HIDES` good (ID 5) as Rawhide in Stockpile storage.
- Move two of a Tanner's three cowhides to player storage when a hide batch reaches the workshop, and return one at a time for existing leather production.
- Show a temporary `Hide N` count on the native Stockpile panel. Multiplayer is disabled.

This is a test candidate, not author-accepted game behavior. World-pile art, a physical Tanner pickup trip, Butcher/Hunter production, trading, and AI are later work.
