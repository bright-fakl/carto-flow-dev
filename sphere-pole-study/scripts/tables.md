| case | grid | method | status | iter. | s | polar mean % | polar max % | other mean % | other max % | compactness loss polar max | others median / max | invalid | overlap % | rotation shift median / max km | M1 clearance |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T1 | 256 | M0 current | completed | 500 | 0.7 | 1.37e+03 | 1.08e+04 | 0.735 | 8.28 | 209 | 1.26 / 19.00 | 3 | 4e-06 | 90.3 / 2.14e+03 |  |
| T1 | 256 | M0fix | completed | 500 | 0.6 | 791 | 6.18e+03 | 1.24 | 16.6 | 105 | 1.24 / 8.20 | 3 | 5e-07 | 57.1 / 886 |  |
| T1 | 256 | (a) M1 | completed | 500 | 0.7 | 123 | 872 | 1.65 | 10.1 | 107 | 1.22 / 5.29 | 1 | 4e-07 | 9.56 / 57.2 | 24 deg |
| T1 | 256 | (b) M2 | completed | 500 | 1.8 | 70.4 | 477 | 1.67 | 18.9 | 252 | 1.19 / 6.20 | 2 | 6e-07 | 31.4 / 252 |  |
| T1 | 512 | M0 current | completed | 500 | 1.2 | 892 | 7.03e+03 | 0.964 | 6.76 | 123 | 1.19 / 12.86 | 4 | 9e-07 | 52.2 / 925 |  |
| T1 | 512 | (a) M1 | completed | 500 | 1.2 | 115 | 782 | 1.34 | 6.2 | 250 | 1.19 / 8.22 | 3 | 1e-06 | 2.03 / 29.1 | 24 deg |
| T1 | 512 | (b) M2 | completed | 500 | 2.3 | 67.9 | 446 | 1.02 | 4.12 | 478 | 1.18 / 9.18 | 2 | 8e-07 | 16.9 / 126 |  |
| T2 | 256 | M0 current | converged | 51 | 0.2 | 1.77 | 9.75 | 0.836 | 1.92 | 1.43 | 1.10 / 1.67 | 0 | 0 | 21.5 / 645 |  |
| T2 | 256 | M0fix | converged | 52 | 0.1 | 0.797 | 7.91 | 0.182 | 0.524 | 1.42 | 1.10 / 1.66 | 0 | 1e-14 | 15.5 / 639 |  |
| T2 | 256 | (a) M1 | converged | 47 | 0.1 | 2.03 | 9.93 | 1.91 | 5.77 | 1.37 | 1.08 / 1.58 | 0 | 1e-14 | 0.818 / 92.6 | none (fallback) |
| T2 | 256 | (b) M2 | converged | 46 | 0.1 | 1.86 | 9.98 | 1.98 | 6.37 | 1.37 | 1.09 / 1.58 | 0 | 0 | 4.87 / 19.2 |  |
| T3 | 256 | M0 current | completed | 500 | 0.5 | 3.4 | 7.8 | 1.82 | 4.07 | 4.75 | 1.00 / 1.63 | 1 | 9e-06 | 92.8 / 973 |  |
| T3 | 256 | M0fix | converged | 411 | 0.3 | 0.847 | 4.78 | 0.703 | 1.11 | 5.53 | 1.00 / 1.58 | 1 | 6e-07 | 58.4 / 551 |  |
| T3 | 256 | (a) M1 | converged | 103 | 0.1 | 0.719 | 8.28 | 0.311 | 0.755 | 5.04 | 1.01 / 1.57 | 0 | 0 | 0.614 / 51 | none (fallback) |
| T3 | 256 | (b) M2 | converged | 103 | 0.6 | 0.424 | 1.65 | 0.315 | 0.865 | 5.66 | 1.01 / 1.56 | 0 | 0 | 3.35 / 71.5 |  |
| T0 | 256 | M0 current | converged | 49 | 0.2 | - | - | 1.38 | 7.48 | - | 1.03 / 2.10 | 1 | 4e-07 | 19.5 / 158 |  |
| T0 | 256 | M0fix | converged | 44 | 0.1 | - | - | 1.21 | 8.97 | - | 1.03 / 1.89 | 0 | 5e-07 | 19.4 / 120 |  |
| T0 | 256 | (a) M1 | converged | 48 | 0.1 | - | - | 1.6 | 8.7 | - | 1.02 / 2.11 | 1 | 8e-07 | 7.28 / 47.6 | 51 deg |
| T0 | 256 | (b) M2 | converged | 115 | 0.3 | - | - | 1.28 | 9.99 | - | 1.03 / 2.06 | 0 | 4e-14 | 22.7 / 106 |  |

| case | region | method | area error % | compactness loss | winding in -> out | error % with rotated input |
|---|---|---|---|---|---|---|
| T1 | Antarctica | M0 current | 1.08e+04 | 3.27 | -1 -> -1 | 945 |
| T1 | Greenland | M0 current | 161 | 209 | 0 -> 0 | 106 |
| T1 | Antarctica | M0fix | 6.18e+03 | 11.3 | -1 -> -1 | 916 |
| T1 | Greenland | M0fix | 143 | 105 | 0 -> 0 | 102 |
| T1 | Antarctica | (a) M1 | 872 | 107 | -1 -> 0 | 831 |
| T1 | Greenland | (a) M1 | 115 | 18.6 | 0 -> 0 | 110 |
| T1 | Antarctica | (b) M2 | 477 | 252 | -1 -> 0 | 794 |
| T1 | Greenland | (b) M2 | 84.7 | 42.2 | 0 -> 0 | 123 |
| T2 | north cap | M0 current | 2.18 | 1.23 | 1 -> 1 | 0.75 |
| T2 | south cap | M0 current | 4.78 | 1.43 | -1 -> -1 | 4.37 |
| T2 | north cap | M0fix | 0.198 | 1.24 | 1 -> 1 | 0.743 |
| T2 | south cap | M0fix | 3.81 | 1.41 | -1 -> -1 | 4.37 |
| T2 | north cap | (a) M1 | 2.18 | 1.22 | 1 -> 1 | 2.2 |
| T2 | south cap | (a) M1 | 4.72 | 1.26 | -1 -> 0 | 4.71 |
| T2 | north cap | (b) M2 | 2.34 | 1.21 | 1 -> 1 | 2.69 |
| T2 | south cap | (b) M2 | 2.94 | 1.29 | -1 -> 0 | 5.38 |
| T3 | north cap | M0 current | 4.63 | 0.769 | 1 -> 1 | 0.94 |
| T3 | south cap | M0 current | 7.8 | 4.75 | -1 -> -1 | 1.87 |
| T3 | north cap | M0fix | 4.78 | 0.751 | 1 -> 1 | 0.137 |
| T3 | south cap | M0fix | 2.23 | 5.53 | -1 -> -1 | 0.766 |
| T3 | north cap | (a) M1 | 1.48 | 0.738 | 1 -> 1 | 1.45 |
| T3 | south cap | (a) M1 | 8.28 | 5.04 | -1 -> 0 | 8.05 |
| T3 | north cap | (b) M2 | 1.65 | 0.739 | 1 -> 1 | 1.48 |
| T3 | south cap | (b) M2 | 1.43 | 5.66 | -1 -> 0 | 6.61 |

| iterations allowed | input | method | status | iter. | s | Antarctica % | Greenland % | mean % |
|---|---|---|---|---|---|---|---|---|
| 500 | as given | M0 current | completed | 500 | 0.7 | 1.08e+04 | 161 | 62.8 |
| 500 | as given | (a) M1 | completed | 500 | 0.7 | 872 | 115 | 7.15 |
| 500 | as given | (b) M2 | completed | 500 | 1.8 | 477 | 84.7 | 4.78 |
| 500 | Antarctica on the equator | M0 current | completed | 500 | 0.7 | 681 | 90 | 5.66 |
| 500 | Antarctica on the equator | (a) M1 | completed | 500 | 0.7 | 755 | 96.2 | 5.55 |
| 500 | Antarctica on the equator | (b) M2 | completed | 500 | 1.8 | 863 | 119 | 6.33 |
| 2000 | as given | M0 current | stalled | 780 | 0.9 | 7.36e+03 | 91.4 | 43.5 |
| 2000 | as given | (a) M1 | completed | 2000 | 2.4 | 121 | 5.35 | 1.9 |
| 2000 | as given | (b) M2 | converged | 1616 | 5.7 | 9.91 | 3.65 | 1.3 |
| 2000 | Antarctica on the equator | M0 current | stalled | 1550 | 1.8 | 150 | 8.96 | 2.08 |
| 2000 | Antarctica on the equator | (a) M1 | completed | 2000 | 2.4 | 98.6 | 4.96 | 2.16 |
| 2000 | Antarctica on the equator | (b) M2 | completed | 2000 | 7.0 | 99.1 | 3.94 | 1.04 |
