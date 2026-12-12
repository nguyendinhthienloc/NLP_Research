# E3 Chặng 1: Alpha Sensitivity Ablation & Cross-Dataset Tier 1 Generalization

## 1. MOCHA Sensitivity Ablation for alpha in w_i = exp(-alpha * n_dup) (28 configs)

### Pooled RW-MC
| label                    |   0.5 |   1.0 |   2.0 |   3.0 |   5.0 |
|:-------------------------|------:|------:|------:|------:|------:|
| Llama 3.3 70B, few-shot  | 0.693 | 0.709 | 0.732 | 0.732 | 0.732 |
| Llama 3.3 70B, zero-shot | 0.502 | 0.498 | 0.506 | 0.504 | 0.499 |
| Llama 4 Scout, few-shot  | 0.292 | 0.297 | 0.258 | 0.262 | 0.256 |
| Llama 4 Scout, zero-shot | 0.216 | 0.214 | 0.248 | 0.265 | 0.270 |
| Qwen 3 30B, few-shot     | 0.808 | 0.842 | 0.836 | 0.812 | 0.807 |
| Qwen 3 30B, zero-shot    | 0.581 | 0.535 | 0.535 | 0.537 | 0.540 |

### Stratified RW-MC
| label                    |   0.5 |   1.0 |   2.0 |   3.0 |   5.0 |
|:-------------------------|------:|------:|------:|------:|------:|
| Llama 3.3 70B, few-shot  | 0.769 | 0.768 | 0.768 | 0.760 | 0.760 |
| Llama 3.3 70B, zero-shot | 0.598 | 0.617 | 0.619 | 0.619 | 0.619 |
| Llama 4 Scout, few-shot  | 0.627 | 0.646 | 0.638 | 0.633 | 0.645 |
| Llama 4 Scout, zero-shot | 0.576 | 0.602 | 0.601 | 0.612 | 0.607 |
| Qwen 3 30B, few-shot     | 0.774 | 0.767 | 0.737 | 0.729 | 0.714 |
| Qwen 3 30B, zero-shot    | 0.619 | 0.616 | 0.615 | 0.615 | 0.615 |

## 2. Cross-Dataset Tier 1 Generalization (CUS-QA Czech & RoSE, 12 lexical configs)

| dataset        | generator                                     |   n_refs |   coll_rate |   mc_all |   mc_filt |   rw_mc_exp2 |   strat_rw_mc |   dhp_eff_rw_mc |   dual_local_rw_mc |
|:---------------|:----------------------------------------------|---------:|------------:|---------:|----------:|-------------:|--------------:|----------------:|-------------------:|
| CUS-QA (Czech) | dataset_qa_cz_orig_llama4scout_few_shot       |      530 |       0.413 |    0.902 |     0.902 |        0.902 |         0.930 |           0.930 |              0.972 |
| CUS-QA (Czech) | dataset_qa_cz_orig_llama4scout_zero_shot      |      530 |       0.589 |    0.916 |     0.923 |        0.923 |         0.895 |           0.902 |              0.965 |
| CUS-QA (Czech) | dataset_qa_cz_orig_llama70b_few_shot          |      530 |       0.281 |    0.909 |     0.916 |        0.916 |         0.916 |           0.930 |              0.895 |
| CUS-QA (Czech) | dataset_qa_cz_orig_llama70b_zero_shot         |      530 |       0.402 |    0.895 |     0.895 |        0.895 |         0.916 |           0.909 |              0.902 |
| CUS-QA (Czech) | dataset_qa_cz_orig_qwen3_30b_few_shot         |      530 |       0.591 |    0.902 |     0.902 |        0.902 |         0.944 |           0.916 |              0.972 |
| CUS-QA (Czech) | dataset_qa_cz_orig_qwen3_30b_zero_shot        |      530 |       0.692 |    0.916 |     0.930 |        0.930 |         0.909 |           0.923 |              0.923 |
| RoSE (EN Sum)  | dataset_rose_cnndm_test_llama4scout_few_shot  |      500 |       0.004 |    0.937 |     0.937 |        0.937 |         0.790 |           0.790 |              0.937 |
| RoSE (EN Sum)  | dataset_rose_cnndm_test_llama4scout_zero_shot |      500 |       0.010 |    0.888 |     0.888 |        0.888 |         0.930 |           0.839 |              0.881 |
| RoSE (EN Sum)  | dataset_rose_cnndm_test_llama70b_few_shot     |      500 |       0.000 |    0.762 |     0.762 |        0.762 |         0.559 |           0.790 |              0.839 |
| RoSE (EN Sum)  | dataset_rose_cnndm_test_llama70b_zero_shot    |      500 |       0.000 |    0.580 |     0.580 |        0.580 |         0.483 |           0.902 |              0.923 |
| RoSE (EN Sum)  | dataset_rose_cnndm_test_qwen3_30b_few_shot    |      500 |       0.000 |    0.476 |     0.476 |        0.476 |         0.937 |           0.881 |              0.958 |
| RoSE (EN Sum)  | dataset_rose_cnndm_test_qwen3_30b_zero_shot   |      500 |       0.000 |    0.091 |     0.091 |        0.091 |         0.825 |           0.895 |              0.795 |
