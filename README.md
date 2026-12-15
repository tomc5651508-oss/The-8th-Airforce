# The 8th Airforce

B-17E Flying Fortress squadron for the IL-2 Great Battles Normandy and Bodenplatte careers. Stock game only, no Jungle Hawks needed.

- The Pe-2 ser.35 becomes the Jungle Hawks B-17E: exterior, cockpit, 7 gun stations with crew, US bomb loads, skins, B-17E flight model figures (jhfm, B-17E only).
- Player squadron "324th Bombardment Squadron" (USA, 91st Bomb Group skin) in both careers: Normandy (West Malling, then Ibsley) and Bodenplatte (Chievres). Pick it in a new career (country USA); it needs the Pe-2 ser.35 (Battle of Moscow) in your account. Day level-bombing missions with stock templates, flights of 6 B-17E.
- 1.6 crew fix: all B-17 gunners sit inside the fuselage. Waist, radio and ball gunners no longer slide out of the aircraft with their animation, waist gunners face their windows, tail gunner sits inside behind his guns, nose gunner's head stays under the glass, top gunner is centred in his ring.
- 1.6.1: all four prop blur disks shown (before: only the two on one wing).
- 1.6.2: tail and ball gunners sit inside the fuselage (same crew files as Jungle Hawks v2.6.17).
- B-17E engine sounds (VSM v7.5 Wright R-1820) in a copy of the stock sound bank.
- 22 nose art pictures as the 4th tactical-code character on both nose sides.
- AAA / dense flak by Stonehouse (portions of the AAA mod, used with his permission): [AAA mod forum post](https://forum.il2-series.com/topic/441-mod-aaa-mod-and-mods-relating-to-aaa/).

## Install
1. Download `The 8th Airforce <version>.zip` from Releases and unzip it anywhere.
2. Run `Install The 8th Airforce.bat`. It finds IL-2 Great Battles through Steam (or asks for the folder) and copies the mod into `MODS`.
3. Enable "The 8th Airforce" in JSGME and start a new Normandy or Bodenplatte career, country USA, 324th Bombardment Squadron.

Without the installer: copy `The 8th Airforce` into `<IL-2>\MODS` and enable it in JSGME.
A git clone needs Git LFS (`MasterBank.bank`, 111 MB, is stored with LFS).

Do not enable together with Jungle Hawks. Every Pe-2 ser.35 in the game becomes a B-17E.
Full notes: `The 8th Airforce\README - The 8th Airforce.txt`. Credits: `NOTICE.txt`.

1.6.3: updated for the IL-2 game update of 25 Nov 2026 (build 20261124): GB Mod Loader 1.6.0, jhfm and planeint rebuilt.

1.6.4: sound rework for the IL-2 game update of 25 Nov 2026 (bank rebuilt on the new stock bank; VSM Sound Mod v7.5 sounds, credited).

1.6.5: updated for the IL-2 game update of 9 Dec 2026 (build 20261204): GB Mod Loader 1.6.0, jhfm and planeint moved to the new build.

1.6.6: fixes the crash at mission start on game build 20261204 (planeint hook jumped to the wrong address in 1.6.5).

1.6.7: B-17 break-off parts fixed (current Jungle Hawks B-17 meshes: each part throws only its own panels; before, cowls and engine parts came off with every damaged part). B-17 default and 324th BS skins rebuilt at full resolution.

1.6.8: B-17 waist and radio room walls matte (no sky showing through the gunner windows); the Pe-2 gunner station box under the B-17 belly removed; new default B-17 skin.

1.6.9: B-17 wing break-off cuts straight with closed ends and the engines stay on the inner wing; pale patches through damage holes fixed.

1.6.10: B-17 torn wing, tailplane and rear fuselage breaks (bent struts, wiring, burnt and bare-metal lips); large loose parts after a break fixed (small strut pieces can still float close to a break at near range); server gbml.ini enabled=1 for dedicated hosts.

1.6.11: B-17 inner parts (ribs, wiring, bomb bay, engines, crew equipment) stay visible in damage holes; small floating strut bits removed; crew speak English (the B-17 belongs to USA); nose art shows for every tactical code; pilot, copilot and nose crew wear the officer cap; dense flak; raid AI (bomber box, escorts, fighter passes); up to 10 aircraft per flight in Quick Mission; 8th Airforce marker HUD. Do not enable Pingu's Better BoX AI 2 (vanilla) together with The 8th Airforce: 1.6.11 includes its own AI.

1.6.12: 8th AF logo and menu branding (title screen, loading screens, menu colours). Dense flak by Stonehouse (used with his permission) credited in the features.

1.6.13: B-17 crew poses (nose gunner kneels inside the nose, waist and top gunners hold their arms down); nose art white by default; German fighters fire on their passes at the bombers, aim ahead of them and come back sooner; Quick Mission up to 20 aircraft per slot, 40 per side, and the 4-aircraft limit on Normandy and three more maps fixed; darker marker labels; 12 new loading screens with the 8th Airforce logo.

1.6.14: 9 new B-17 bomb group skins: 91st, 303rd, 306th, 100th, 95th (2), 384th (2) and 401st BG. The career 324th BS now flies its 91st BG skin.

1.6.17: AI B-17s no longer dogfight: they refuse orders to fight aircraft, weave gently when attacked out of formation and roll more slowly. B-17 wingmen follow the line the leader flew. Up to four B-17 boxes (40 aircraft) fly as one combat wing. 18 loading screens. Includes the unreleased 1.6.15 and 1.6.16 tests. Not flown before release.

1.6.18: multiplayer fix: B-17 gunners no longer float or sit out of place in multiplayer. The server must install this version too, with Mods ON (`modes = 1` in `data\startup.cfg`); the steps are in the README in the mod folder and in the release notes. Server-flown (AI) B-17s still use the stock AI and the Pe-2 flight model. Tested offline only, not yet in a real multiplayer session.

1.6.19: AI planes flown by a server now use this mod's AI, and server-flown B-17s the B-17 flight model. The server and every player must update together; the server steps are in the README in the mod folder and in the release notes. B-17 default skin is now bare metal with blue cowlings; the olive one is still in the skin list as JH_B17E_Late_WT. Tested offline only, no mission was flown on a server; the skin was not seen in game.

1.6.20: new 8th Airforce logo (8th AF badge with blood stains, "th" painted in blood, USAAF and Luftwaffe officer caps beside "Pingu's") on the title screen, main menu and loading screens; 11 more loading screens from B-17 flights (29 in all). Not seen in game before release.
