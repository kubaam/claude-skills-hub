# Lessons (binding; append one numbered line after every fix round: what was found, what fixed it)

Seeded from the kits in FIND MORE. Each line: problem -> fix (source).
1. Passing numbers is not passing: a render passed every automatic check and still looked like a horror film -> always open and look at the sheets (make-short).
2. Builders score their own work ~2 points too high -> only a fresh critic scores (make-short).
3. Every 8th frame dark = lost GL state under GPU overload -> one render at a time, lower --concurrency (inkbeat).
4. Anything initialised once per browser tab flickers between tabs -> every frame is a pure function of the frame number: no Math.random, Date, performance.now, no caches keyed by Object3D.id (inkbeat).
5. Dotted, crawling ink on grazing floors -> lower outline.jumpEdges; sub-pixel sticks twinkle -> outline.minPx (inkbeat).
6. Coplanar boxes z-fight and ink a flickering blob -> offset >= 1 cm, decals 3-4 mm proud, frames only touch (inkbeat).
7. A per-object material cache grew every shot until Chrome ran out of memory -> bound every cache (inkbeat).
8. Billboards that pitch with the camera sink their feet into the floor -> yaw-only cards (Stick3D-Pack, cartoon kits).
9. 7,906 framing errors in v2 -> logic + framing checkers on every frame before render; v3 had 0 (animated-shorts-kit).
10. Narrow vertical frame: at 4 m and fov 40 only +-0.8 m is visible -> stage characters in depth (cartoon-short-kit).
11. Text on curved props rendered mirrored -> planar UVs and a still check of every sign (cartoon-short-kit).
12. A cut detector counts fast camera moves as cuts -> check a few by eye before trusting the number (animated-shorts-kit).
13. Haze, grain, wide bloom and lifted blacks read as cheap -> crisp look, grain 0, bloom only on practical cores (inkbeat).
14. The renderer's raw ETA is unreliable -> report frames done / total and the measured rate (Stick3D-Pack).
15. Cloud renders take ~1.5 h for 15 s vs ~30 s locally -> always render on the user's computer (animated-shorts-kit).
