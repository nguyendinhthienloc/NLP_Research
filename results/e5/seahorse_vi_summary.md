# E5 Real SEAHORSE Vietnamese Pilot Results

Source: `mtc/seahorse_dataset_with_articles` (Vietnamese XL-Sum subset). Joined non-reference summaries with gold `model=reference` and non-null Q4/Q5: **N = 4887** across **2144** articles and **5** systems. Human target `h = (Q4 + Q5) / 2`.

## 1. Accent-Aware VI ROUGE vs. Default ASCII `[a-z0-9]` ROUGE

| rouge_type   |   mean_vi |   mean_ascii |   mean_abs_diff |   r_hum_vi |   r_hum_ascii |   delta_r_hum |
|:-------------|----------:|-------------:|----------------:|-----------:|--------------:|--------------:|
| rouge1       |    0.3262 |       0.5230 |          0.1978 |     0.3098 |        0.2802 |        0.0295 |
| rouge2       |    0.1710 |       0.2572 |          0.0912 |     0.2870 |        0.2984 |       -0.0114 |
| rouge4       |    0.0488 |       0.1027 |          0.0571 |     0.2289 |        0.2544 |       -0.0255 |
| rougeL       |    0.2717 |       0.3712 |          0.1026 |     0.2914 |        0.2700 |        0.0214 |

## 2. Tier 2 PPI++ Few-Shot Budget Curves (K = 13, proxy-human ρ = 0.656, R = 200)

|   n | method     |   rmse_mean |   mc_mean |   ci95_coverage |   ci95_width_mean |   lambda_mean |
|----:|:-----------|------------:|----------:|----------------:|------------------:|--------------:|
|  20 | proxy_only |      0.0982 |    0.9835 |        nan      |          nan      |        1.0000 |
|  20 | human_only |      0.1806 |    0.2706 |          0.9254 |            0.8355 |        0.0000 |
|  20 | ppi        |      0.1697 |    0.3203 |          0.9327 |            0.7517 |        1.0000 |
|  20 | ppipp      |      0.1513 |    0.3285 |          0.9042 |            0.6320 |        0.5796 |
|  50 | proxy_only |      0.0982 |    0.9835 |        nan      |          nan      |        1.0000 |
|  50 | human_only |      0.1201 |    0.3708 |          0.9408 |            0.5168 |        0.0000 |
|  50 | ppi        |      0.1013 |    0.4478 |          0.9446 |            0.4502 |        1.0000 |
|  50 | ppipp      |      0.0924 |    0.4608 |          0.9338 |            0.3920 |        0.6047 |
| 100 | proxy_only |      0.0982 |    0.9835 |        nan      |          nan      |        1.0000 |
| 100 | human_only |      0.0837 |    0.5133 |          0.9350 |            0.3619 |        0.0000 |
| 100 | ppi        |      0.0726 |    0.5831 |          0.9485 |            0.3168 |        1.0000 |
| 100 | ppipp      |      0.0649 |    0.6121 |          0.9327 |            0.2778 |        0.6036 |
| 200 | proxy_only |      0.0982 |    0.9835 |        nan      |          nan      |        1.0000 |
| 200 | human_only |      0.0626 |    0.6579 |          0.9138 |            0.2513 |        0.0000 |
| 200 | ppi        |      0.0504 |    0.7070 |          0.9531 |            0.2239 |        1.0000 |
| 200 | ppipp      |      0.0470 |    0.7421 |          0.9308 |            0.1959 |        0.5925 |
