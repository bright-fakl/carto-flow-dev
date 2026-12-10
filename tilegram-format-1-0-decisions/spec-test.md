# Test of the tilegram specification (PR 259)

A fresh agent got the specification page, the schema and two exported documents, wrote a reader/validator/editor and three producers, and only then used carto-flow as a black box. Condensed from its report; its code was in a temporary folder.

Verdict: the core of an editor can be built from the specification alone. Both readers rejected all 31 invalid documents; edge and corner adjacency and the assignment were identical on the 44 documents both accepted; assignment-only edits inside the layout window applied.

| id | gap | evidence |
|---|---|---|
| G1 | the pieces rule has no tolerance; every island counts | group outlines 0.001 to 0.1 tile widths apart: carto-flow 1 part, test reader 2. Maine has 212 island polygons, so Northeast has 290 parts |
| G2 | no way to know which tiles may be used | moving a tile of `export_states.json` to `[25,0,0]` is valid; `apply_tilegram` rejects it as outside the layout window |
| G3 | valid documents reported as "Invalid tilegram document" | unassigning a region |
| G4 | validity cases not in the table | `edges: [[3,3]]` and a shape with `group: "nowhere"`: the two readers differed |
| G5 | "holes or gaps" undefined | |
| G6 | size limit not mentioned | tile `[1000,-1000,0]`: "span more than 200000 lattice tiles" |
| G7 | neighbors of the given examples are 2e-7 to 3e-7 apart | both readers use the lists |
| G8 | relation "touch" undefined | not compared |
| G9 | removing a region leaves relations and shapes that name it | |
| G10 | whole-number and zero-area details | `7.0` accepted by both |
| G11 | text and schema differ on `producer`, `shapes`/`href`, `contiguous`; schema link | |
| G12 | a 1.x with a new lattice type would fail the 1.0 schema | not run |
| G13 | small open points: relation weight 0, `a == b`, `center` outside the tile | |
