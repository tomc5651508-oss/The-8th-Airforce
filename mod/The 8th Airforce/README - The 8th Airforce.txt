The 8th Airforce 1.6.20 - B-17E squadron for the Normandy and Bodenplatte careers
=======================================================================================

PRIVATE BUILD. The B-17E exterior, cockpit, turret guns, crew seating and skins are the Jungle Hawks WT build
parts. They contain War Thunder (Gaijin) derived assets. Do not upload or share this pack publicly.

WHAT IT DOES
- Replaces the Pe-2 ser.35 with the Jungle Hawks B-17E Flying Fortress (same swap as Jungle Hawks 2.5 WT):
  exterior, cockpit, 7 gun stations with crew, US bomb loads (AN-M57 / M64 / M65 on the FAB slots), skins,
  menu names, flight model figures (jhfm: 22,000 kg, R-1820-65 x4 thrust table).
  1.5: all gunner stations re-aligned to the stock gunner convention (calibrated on stock B-26, He 111, Li-2,
  Ju 88): turret files, gunner bots, figure files and aim poses (new JH_B17 Top/Ball/Nose/Tail/Radio keyframes);
  arms and torso follow the gun.
  1.6: crew inside the fuselage (JhCREW 23 Nov): waist, radio and ball gunner bodies no longer slide out with
  the sit/aim animation (body tracks hold the rest pose); waist gunners face their windows (left = mirror of
  right); tail gunner seated inside forward of the guns; nose gunner head under the glass; top gunner centred
  in the ring. Hands can leave the grips when a gun swings far from rest. Prop blur update
  from Jungle Hawks v2.6.10 on the exterior LOD0/LOD1.
  1.6.1: all four prop blur disks shown (blur vertices of engines 1, 3 and 4 were drawn on the bones of
  engines 2 and 1; now each engine's own).
  1.6.2: tail and ball gunners inside the fuselage. Same two crew files as Jungle Hawks v2.6.17
  (JH_B17_Ball.mkf: body track held at the arg-0 pose; P4_b17_Gun_10.txt: tail gunner position and facing).
  1.6.3: updated for the IL-2 game update of 25 Nov 2026 (game build 20261124): GB Mod Loader 1.6.0 (Dusty's fix,
  GBML.dll + winmm.dll, the same files as Jungle Hawks v2.6.19), jhfm and planeint rebuilt for the new build.
  The 1.6.2 loader and plugins refuse to start on the new game build.
  1.6.4: sound rework for the IL-2 game update of 25 Nov 2026 (game build 20261124): MasterBank.bank rebuilt on the new
  stock bank (all 1913 game events resolve), B-17E VSM engine sounds kept, VSM gun rounds layered on every gun,
  cockpit nose/gunner positions with a breech clack, VSM layer under bombs and hits. Sounds from VSM Sound Mod v7.5
  (open source, used with credit; see CREDITS - VSM sounds.txt).
  1.6.5: updated for the IL-2 game update of 9 Dec 2026 (game build 20261204): GB Mod Loader 1.6.0 build guard,
  jhfm and planeint moved to the new build. Flight model and sounds unchanged (the update did not change the sound banks).
  1.6.6: fixes the crash at mission start on game build 20261204: planeint's hook jumped to the wrong
  address in 1.6.5. Only planeint.dll changed.
  1.6.7: B-17 break-off parts fixed: the B-17 meshes are the current Jungle Hawks meshes (each part throws
  only its own panels; before, cowls and engine parts came off with every damaged part). B-17 default and
  324th BS skins rebuilt at full resolution (they were 512 px skins scaled up).
  1.6.8: new B-17 default skin (also the 324th BS skin and the stock skin slots).
  1.6.8: B-17 waist and radio room walls matte (no sky reflection through the gunner windows).
  1.6.8: Pe-2 gunner stations (box with gunner under the B-17 belly) hidden.
  1.6.9: B-17 wing break-off cuts straight with closed ends, engines stay on the inner wing; pale patches through
  damage holes fixed.
  1.6.10: B-17 torn wing, tailplane and rear fuselage breaks (bent struts, wiring, burnt and bare-metal lips);
  large loose parts after a break fixed (small strut pieces can still float close to a break at near range);
  server gbml.ini enabled=1 for dedicated hosts.
  1.6.11: raid AI (Better BoX AI now in this pack; settings in bin\game\gbml\bbai.ini [Raid]):
  - AI bombers fly the combat box of B-17 Flying Fortress: The Mighty 8th; the AI leader holds 210-235 km/h
    indicated so the box stays together. If you lead, fly about 235 km/h indicated.
  - Escort fighters fly high cover, flank and ahead stations, engage fighters near the bombers and return.
  - German fighters attack bombers in fast passes; in missions from 1 February 1945 a quarter of them
    ram a bomber after their first pass.
  - Fw 190s are no longer named Zero in the markers (Jungle Hawks was detected by mistake).
  1.6.11: Quick Mission Builder: up to 10 aircraft per flight (dogfight page, all four flights, all stock maps).
  Runway starts place at most 6 friendly aircraft per flight; air starts place all 10.
  1.6.20: new 8th Airforce logo: the 8th AF badge with blood stains, "th" painted in blood, and a USAAF and a
  Luftwaffe officer cap beside "Pingu's". On the title screen, the main menu and all loading screens. 11 more
  loading screens from B-17 flights (29 in all). Not seen in game before release.
  1.6.19: multiplayer: AI planes flown by the server now use this mod's AI, and server-flown B-17s the B-17 flight model.
  Before, the server used the stock AI and the Pe-2 flight model.
  - SERVER ADMINS: the server and every player must update together. Old and new versions do not match, and the
    server kicks players who do not match.
    1. Put the same mod version on the server as the players have, and enable it there.
    2. Mods ON for the server: data\startup.cfg, section [KEY = system], modes = 1.
    3. Check bin\game\gbml.ini. The file in this update already has these lines. A server with a gbml.ini of its
       own must add them by hand:
         [multiplayer]
         handshake=1
         [server]
         enabled=1
         [server_plugins]
         serverfiles=1
         jhfm=1
         bbai=1
    4. Restart DServer.exe.
    5. bin\game\gbml_server_log.txt must end with "server: 3 plugin(s) running, 0 refused or failed".
    If the AI causes trouble on the server, set bbai=0 under [server_plugins]: the flight models stay on.
  AI attacks out of the sun and sun glare in AI aiming stay off on the server. Tested offline only: the server program starts
  with all three plugins. No mission was flown on a server.
  1.6.19: B-17 default skin is now bare metal with blue cowlings; the olive one is still in the skin list as JH_B17E_Late_WT.
  Not seen in game before release.
  1.6.18: multiplayer fix: B-17 gunners (for example the top gunner) no longer float or sit out of place in multiplayer.
  Server steps: see 1.6.19.
  1.6.17: six more loading screens (18 in all).
  1.6.17: AI B-17s do not dogfight any more. Out of formation and under attack they fly a wide gentle weave, and the AI
  rolls them more slowly. Not flown yet. Settings: bbai.ini [Raid] heavy_evade, the evade_ lines and heavy_roll_limit.
  1.6.16: up to four B-17 boxes fly as one combat wing: high box above and to the right, low box below and to the left,
  a fourth box in trail. The leader holds formation speed until 12 km from the target. Not flown yet.
  Settings: bbai.ini [Raid] wing_formation and the wing_ lines below it.
  1.6.15: B-17 wingmen fly the line the leader flew, slightly delayed and offset back, up and to the side. The box no
  longer swings with the leader's nose, and formation_side_sign is now +1 (from the game's code, not confirmed in flight; it also
  swaps left and right in fighter pair formations). Fewer slot calculations; bbai_log.txt shows the AI time once a minute. Settings: bbai.ini [Raid] follow_trail, trail_smooth_m.
  1.6.14: bomb group skins: 9 new B-17 skins for the 91st, 303rd, 306th, 100th, 95th (2), 384th (2) and 401st Bomb
  Groups. The career 324th BS now flies its 91st BG skin.
  1.6.13: B-17 crew poses: the nose gunner kneels inside the nose with his hands on the gun (his legs were outside the
  aircraft); the waist and top gunners hold their arms down (they were up in the air) and the top gunner stands under his dome.
  1.6.13: 12 new loading screens from B-17 flights with the 8th Airforce logo, in place of the four text cards.
  1.6.13: fixed 4 aircraft per flight on Normandy and three more maps (scg 21, 24, 26, 36) when the menu said 10.
  1.6.13: Quick Mission Builder: up to 20 aircraft in each of the four slots. Aircraft 11-20 fly as a second flight
  with a leader, 1.2 km behind the first, with the same type, skill and loadout. Runway starts still place at most 6
  friendly aircraft per slot. 80 aircraft is a heavy load for the PC: raise the numbers in steps.
  1.6.13: German fighters now fire on their passes (they held fire: the limits were made for fighter targets), aim
  ahead of the bomber, and do not drift far away between passes. Settings: bbai.ini [Raid] gun_*, aim_*, setup_far_m.
  1.6.13: B-17 nose art is white by default (it was black, colour 0, so the pictures did not show): the 324th BS
  career codes use colour 1 (white) for the nose art, and the nose art character only offers white.
  1.6.11: 8th Airforce marker HUD (new plugin gbml\eighthhud.dll, settings in gbml\eighthhud.ini):
  - The Pe-2 ser.35 slot is called B-17E; every other plane has the game's own name. Friend and enemy markers have
    the game's own colours.
  - B-17 markers show the place in the combat box (B-17E Lead 1, High 4, Low 2), friendly ones coloured by squadron:
    lead navy, high blue, low violet (dark since the fix after 1.6.12: the white lead labels could not be read against bright sky).
    The small plan of the nearest friendly box is now off, because its triangles looked like aircraft markers (plan = 1 turns it on).
    It uses the game's markers: with markers off nothing is shown.
  1.6.11: B-17 damage: inner parts (ribs, wiring, bomb bay, engines, crew equipment, dark inner skin) stay visible after a hit. Before,
  the game removed them as soon as that part was damaged. Small floating strut pieces near the breaks removed.
  1.6.11: crew speak English: the B-17E belongs to USA in the menus and in missions (was Soviet Union).
  1.6.11: nose art shows for every tactical code (before, only with a picture character as the 4th character).
  1.6.11: pilot, copilot and nose crew wear the officer cap.
  1.6.11: Stonehouse's Dense Flak: heavier AAA fire, made by Stonehouse and used with permission (see CREDITS.txt).
  1.6.12: 8th AF logo and menu branding: title screen, loading screens and menus in 8th Airforce style (data\swf\il2\eighthaf):
  logo on the main menu, B-17 boot screen, navy / red / white menu colours, and 18 loading
  screens from B-17 flights (1.6.13: pictures with the logo, no text cards). gamesplash.gfx and preloader.gfx are new in the pack.
- Dense flak by Stonehouse (used with his permission): gunner AI and heavy gun settings from Stonehouse's AAA mod.
- Adds the PLAYER squadron "324th Bombardment Squadron" (id 103801, country USA) to two careers
  (1.6: selectable in the career squadron list; it also flies as AI in other pilots' missions):
  Normandy (scg 22):    West Malling 15.04.1944 - 21.07.1944, Ibsley 22.07.1944 - 22.08.1944
  Bodenplatte (scg 18): Chievres 08.10.1944 - 01.04.1945
  Airfields, dates and flight counts are copied from the stock B-26 squadrons 556th BS (Normandy) and
  584th BS (Bodenplatte). The 8th Air Force B-17 bases in East Anglia are outside both maps, so the
  squadron uses these fields.
  Missions (day level bombing, flights of 6 B-17E): Bomb Troops, Bomb Enemy Airfield, Bomb Railway Junction,
  Bomb Supply Dump, Bomb Artillery (stock mission templates "day", Normandy from 06.06.1944 "dday-day").
  1.6 ships scg\Scripts\22/18planes-to-missions.cfg and 22/18planes-effectiveness.cfg = stock + the B-17E
  (Pe-2 ser.35) entries, and a squadron card with a drawn emblem (swf\il2\squadrons\103801).
- B-17E engine sounds: VSM v7.5 Wright R-1820 samples in cloned copies of the Pe-2 ser.35 engine, start-up,
  starter and engine-damage events (data\Audio\MasterBank.bank = stock 20 May 2026 bank + those clones;
  every stock event unchanged).
- Nose art: 22 pictures from B-17 Flying Fortress: The Mighty 8th Redux, as tactical-code character 4 on both
  nose sides. Tail code = characters 1-3 (squadron code DF + aircraft letter). The 4th character chooses the nose art;
  letters, digits and blank also show one of the 22 pictures. Each 324th BS aircraft in the careers carries
  its own nose art. Pictures by character:
  ! All American   # Baby Boomer   $ Big Bad Wulf   % Blonde Bombshell   & Bomb Girl   ' Feather Merchant
  ( Froggy   ) Hatchet Hannah   + Hellzapoppin   . Maximum Effort   / Mighty Mouse   : Old Mother B
  ; Ship of the Desert   < Skunker   = Superstitious Aloysius   > Target for Tonight   ? The Burro
  @ The Crew   [ The Ogres   ] Thunder Chief   ^ Uncle Sam   _ Worry Bird
  The decal sheet is white-keyed like the stock code sheets; the game tints it with the code colour, so the nose art
  uses white (colour 1) only. Tail code colours are unchanged.
- Squadron skin: JH_8AF_91BG_324BS_DF_OD (91st Bomb Group, codes DF, Triangle A) on every 324th BS aircraft; the jungle camo
  skin (41-2504) stays in the hangar list only.
- Works without Jungle Hawks.

REQUIREMENTS
- IL-2 Great Battles with Battle of Normandy and/or Battle of Bodenplatte, and the Pe-2 ser.35 (Battle of
  Moscow aircraft). To fly the squadron in a career you must own the Pe-2 ser.35.
- JSGME. The pack carries GB Mod Loader 1.6.0 (bin\game\winmm.dll + GBML.dll, for game build 20261204) with four plugins:
  planeint (mode=uniform: modified plane scripts, single player) and jhfm (B-17E figures only; every other
  aircraft keeps its stock flight model), bbai (flight AI) and eighthhud (markers).

INSTALL
1. Copy the folder "The 8th Airforce" into <IL-2>\MODS.
2. Enable it in JSGME.
3. Start a NEW Normandy or Bodenplatte career, pick country USA, then the 324th Bombardment Squadron.
   Careers started before the pack was enabled keep their old squadron list.
Remove: disable in JSGME. Back up data\Career\cp.db before you remove the pack while a career runs.

DO NOT COMBINE WITH
- Jungle Hawks (any version): both packs write bin\game\gbml.ini, the Pe-2 ser.35 files and (JH) scg\22.
- Other mods that change scg\22 or scg\18 squadrons.cfg, skins.cfg, squadrons-codes.cfg, the career
  airfield files (locations\**\*.ldfbin) or scg\Scripts 22/18 planes-to-missions / planes-effectiveness.

- Do not enable Pingu's Better BoX AI 2 (vanilla) together with The 8th Airforce: 1.6.11 includes its own AI.
- Other mods that change data\swf\interface.gfx or the Quick Mission files in data\scg (blocks_quickmission,
  templates\701). Maps that bring their own Quick Mission files keep 4 aircraft per flight.

KNOWN LIMITS
- Every Pe-2 ser.35 in the game becomes a B-17E, also in the Stalingrad, Moscow and Kuban careers and in QMB.
- The sound bank replaces the game's MasterBank.bank (JSGME backs the original up). A game update that changes
  the stock bank needs a rebuild of this pack; other sound mods that replace MasterBank.bank conflict.
- Flight altitude, bomb loads and fuel in the careers follow the Jungle Hawks B-17E rules for the Pe-2 ser.35 slot
  (planes-to-missions entries copied from Jungle Hawks); mission profiles are the stock day-bomber templates.
- The squadron card is new (id 103801 has no stock card); its emblem is a drawn badge, not a historical one.
- A game update that changes the Normandy or Bodenplatte squadron files needs a rebuild of this pack.
- Not flown in game before release of this build.

Files: SHA256.json lists every file with its hash. Build tools: D:\Steam\Il2Mods1946\scripts\eighth_af.
