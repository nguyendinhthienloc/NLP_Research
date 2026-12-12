# E5 Chặng 1C: 100% Zero-Leakage PPI++ on Real SEAHORSE Vietnamese

N = 4887 real Vietnamese system summaries; K = 11 evaluated metrics (entire character n-gram family held out); proxy = `char_f1_4` (proxy-human ρ = 0.313, zero contact with `h`), R = 200 draws.

|   n | method     |   rmse_mean |   mc_mean |   ci95_coverage |   ci95_width_mean |   lambda_mean |
|----:|:-----------|------------:|----------:|----------------:|------------------:|--------------:|
|  20 | proxy_only |      0.5621 |    0.7455 |        nan      |          nan      |        1.0000 |
|  20 | human_only |      0.1852 |    0.2722 |          0.9241 |            0.8420 |        0.0000 |
|  20 | ppi        |      0.1921 |    0.2514 |          0.9205 |            0.8625 |        1.0000 |
|  20 | ppipp      |      0.1851 |    0.2715 |          0.9109 |            0.8112 |        0.5125 |
|  50 | proxy_only |      0.5621 |    0.7455 |        nan      |          nan      |        1.0000 |
|  50 | human_only |      0.1223 |    0.3586 |          0.9418 |            0.5198 |        0.0000 |
|  50 | ppi        |      0.1243 |    0.3525 |          0.9382 |            0.5315 |        1.0000 |
|  50 | ppipp      |      0.1207 |    0.3843 |          0.9350 |            0.5077 |        0.5190 |
| 100 | proxy_only |      0.5621 |    0.7455 |        nan      |          nan      |        1.0000 |
| 100 | human_only |      0.0849 |    0.5018 |          0.9355 |            0.3639 |        0.0000 |
| 100 | ppi        |      0.0900 |    0.4573 |          0.9318 |            0.3708 |        1.0000 |
| 100 | ppipp      |      0.0849 |    0.5009 |          0.9309 |            0.3567 |        0.5576 |
| 200 | proxy_only |      0.5621 |    0.7455 |        nan      |          nan      |        1.0000 |
| 200 | human_only |      0.0629 |    0.6600 |          0.9173 |            0.2530 |        0.0000 |
| 200 | ppi        |      0.0654 |    0.6092 |          0.9073 |            0.2572 |        1.0000 |
| 200 | ppipp      |      0.0625 |    0.6622 |          0.9068 |            0.2483 |        0.5899 |
