# TODO B & B2 Primary-Source Verification (Fetched 2026-12-13)

## B2: Licenses & Terms
- nthonywchen/MOCHA (GitHub): No LICENSE file and no license stated in README.md (public research release; underlying datasets retain original terms).
- eiglerl/meta-judge (GitHub): No LICENSE file and no license stated in README.md (public research release accompanying Eigler et al., ACL 2026 SRW).

## TODO B Source: src/generation/generate.py
`
from transformers import pipeline
from pathlib import Path
from tqdm import tqdm
import argparse
import torch, json, itertools, time
from human_feedback_datasets.processed_dataset import ProcessedDataset, Example
from human_feedback_datasets.prompts import (
    # SUMMARIZATION_PROMPT_V2, CUS_QA_PROMPT, CUS_QA_PROMPT_GEMINI_1, 
    # CUS_QA_PROMPT_GEMINI_2, CUS_QA_PROMPT_GEMINI_3, MOCHA_PROMPT, 
    # MOCHA_PROMPT_2, ROSE_PROMPT_LONG, ROSE_PROMPT_OPTIMIZED
    CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT,
    CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT,

    MOCHA_ZERO_SHOT_PROMPT, MOCHA_FEW_SHOT_PROMPT,
    MOCHA_ZERO_SHOT_REASONING_PROMPT, MOCHA_FEW_SHOT_REASONING_PROMPT,

    ROSE_ZERO_SHOT_PROMPT, ROSE_FEW_SHOT_PROMPT,
    ROSE_ZERO_SHOT_REASONING_PROMPT, ROSE_FEW_SHOT_REASONING_PROMPT,
    
    WMT_ZERO_SHOT_PROMPT, WMT_FEW_SHOT_PROMPT,
    WMT_ZERO_SHOT_REASONING_PROMPT, WMT_FEW_SHOT_REASONING_PROMPT
)
from human_feedback_datasets.alternative_prompts import (
    CUS_QA_ZERO_SHOT_PROMPT_TESTING_1, CUS_QA_FEW_SHOT_PROMPT_TESTING_1,
    CUS_QA_ZERO_SHOT_PROMPT_TESTING_2, CUS_QA_FEW_SHOT_PROMPT_TESTING_2,
    CUS_QA_ZERO_SHOT_PROMPT_TESTING_3, CUS_QA_FEW_SHOT_PROMPT_TESTING_3,
    CUS_QA_ZERO_SHOT_PROMPT_TESTING_4, CUS_QA_FEW_SHOT_PROMPT_TESTING_4,
    CUS_QA_ZERO_SHOT_PROMPT_TESTING_5, CUS_QA_FEW_SHOT_PROMPT_TESTING_5
)
from typing import Any, List, Iterable, Dict, TypeVar, Set, Tuple

# --- DEFAULT GLOBAL PARAMS ---
DEFAULT_GENERATION_PARAMS = {
    "max_new_tokens": 400,
    "do_sample": False,
}

# ADD MODEL LOAD CONFIG

# --- 1. MODEL CONFIGS ---
MODEL_CONFIGS = {
    "qwen3": {
        "model_id": "Qwen/Qwen3-Next-80B-A3B-Instruct",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
    "qwen3_14b": {
        "model_id": "Qwen/Qwen3-14B",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
    "qwen3_30b": {
        "model_id": "Qwen/Qwen3-30B-A3B-Instruct-2507",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
    "qwen3_30b_thinking": {
        "model_id": "Qwen/Qwen3-30B-A3B-Thinking-2507",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
    "llama8b": {
        "model_id": "meta-llama/Llama-3.1-8B-Instruct",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
    "llama70b": {
        "model_id": "meta-llama/Llama-3.3-70B-Instruct",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
    "llama4scout": {
        "model_id": "meta-llama/Llama-4-Scout-17B-16E-Instruct",
        "params": DEFAULT_GENERATION_PARAMS.copy()
    },
}

# --- 2. DATASET CONFIGS ---
DATASET_CONFIGS = {
    "rose_cnndm_validation": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/rose_cnndm_validation.jsonl'),
        "prompts": [ROSE_ZERO_SHOT_PROMPT, ROSE_FEW_SHOT_PROMPT],
        "reasoning_prompts": [ROSE_ZERO_SHOT_REASONING_PROMPT, ROSE_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_text: {source}\nreference_summary: {reference}\ndamage_level: {damage_level}"
    },
    "rose_cnndm_test": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/rose_cnndm_test.jsonl'),
        "prompts": [ROSE_ZERO_SHOT_PROMPT, ROSE_FEW_SHOT_PROMPT],
        "reasoning_prompts": [ROSE_ZERO_SHOT_REASONING_PROMPT, ROSE_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_text: {source}\nreference_summary: {reference}\ndamage_level: {damage_level}"
    },
    "rose_cnndm_protocol": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/rose_cnndm_protocol.jsonl'),
        "prompts": [ROSE_ZERO_SHOT_PROMPT, ROSE_FEW_SHOT_PROMPT],
        "reasoning_prompts": [ROSE_ZERO_SHOT_REASONING_PROMPT, ROSE_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_text: {source}\nreference_summary: {reference}\ndamage_level: {damage_level}"
    },
    "rose_xsum": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/rose_xsum.jsonl'),
        "prompts": [ROSE_ZERO_SHOT_PROMPT, ROSE_FEW_SHOT_PROMPT],
        "reasoning_prompts": [ROSE_ZERO_SHOT_REASONING_PROMPT, ROSE_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_text: {source}\nreference_summary: {reference}\ndamage_level: {damage_level}"
    },
    "rose_cnndm_protocol_gpt3": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/rose_cnndm_protocol_gpt3.jsonl'),
        "prompts": [ROSE_ZERO_SHOT_PROMPT, ROSE_FEW_SHOT_PROMPT],
        "reasoning_prompts": [ROSE_ZERO_SHOT_REASONING_PROMPT, ROSE_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_text: {source}\nreference_summary: {reference}\ndamage_level: {damage_level}"
    },
    
    "mocha_train": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/mocha_train.jsonl'),
        "prompts": [MOCHA_ZERO_SHOT_PROMPT, MOCHA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [MOCHA_ZERO_SHOT_REASONING_PROMPT, MOCHA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "passage: {context}\nquestion: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "mocha_test": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/mocha_test.jsonl'),
        "prompts": [MOCHA_ZERO_SHOT_PROMPT, MOCHA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [MOCHA_ZERO_SHOT_REASONING_PROMPT, MOCHA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "passage: {context}\nquestion: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "mocha_validation": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/mocha_validation.jsonl'),
        # "path": Path('/home/eiglerl/dev/school/master_thesis/datasets/mocha_validation.jsonl'),
        "prompts": [MOCHA_ZERO_SHOT_PROMPT, MOCHA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [MOCHA_ZERO_SHOT_REASONING_PROMPT, MOCHA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "passage: {context}\nquestion: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "mocha_minimal_pairs": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/mocha_minimal_pairs.jsonl'),
        "prompts": [MOCHA_ZERO_SHOT_PROMPT, MOCHA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [MOCHA_ZERO_SHOT_REASONING_PROMPT, MOCHA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "passage: {context}\nquestion: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },

    "qa_cz_en": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/qa_text-CZ_dev_en_binary.jsonl'),
        "prompts": [CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "question: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "qa_cz_orig": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/qa_text-CZ_dev_orig_binary.jsonl'),
        "prompts": [CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT],
        "testing_prompts": [    
            CUS_QA_ZERO_SHOT_PROMPT_TESTING_1, CUS_QA_FEW_SHOT_PROMPT_TESTING_1,
            CUS_QA_ZERO_SHOT_PROMPT_TESTING_2, CUS_QA_FEW_SHOT_PROMPT_TESTING_2,
            CUS_QA_ZERO_SHOT_PROMPT_TESTING_3, CUS_QA_FEW_SHOT_PROMPT_TESTING_3,
            CUS_QA_ZERO_SHOT_PROMPT_TESTING_4, CUS_QA_FEW_SHOT_PROMPT_TESTING_4,
            CUS_QA_ZERO_SHOT_PROMPT_TESTING_5, CUS_QA_FEW_SHOT_PROMPT_TESTING_5
                            ],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "question: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "qa_sk_en": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/qa_text-SK_dev_en_binary.jsonl'),
        "prompts": [CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "question: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "qa_sk_orig": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/qa_text-SK_dev_orig_binary.jsonl'),
        "prompts": [CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "question: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "qa_uk_en": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/qa_text-UA_dev_en_binary.jsonl'),
        "prompts": [CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "question: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },
    "qa_uk_orig": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/qa_text-UA_dev_orig_binary.jsonl'),
        "prompts": [CUS_QA_ZERO_SHOT_PROMPT, CUS_QA_FEW_SHOT_PROMPT],
        "reasoning_prompts": [CUS_QA_ZERO_SHOT_REASONING_PROMPT, CUS_QA_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "question: {source}\ninput_answer: {reference}\ndamage_level: {damage_level}"
    },


    "wmt_24_cs_uk": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/wmt_2024/wmt_2024_cs-uk.jsonl'),
        "prompts": [WMT_ZERO_SHOT_PROMPT, WMT_FEW_SHOT_PROMPT],
        "reasoning_prompts": [WMT_ZERO_SHOT_REASONING_PROMPT, WMT_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_sentence: {source}\nreference_translation: {reference}\ndamage_level: {damage_level}"
    },
    "wmt_24_en_is": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/wmt_2024/wmt_2024_en-is.jsonl'),
        "prompts": [WMT_ZERO_SHOT_PROMPT, WMT_FEW_SHOT_PROMPT],
        "reasoning_prompts": [WMT_ZERO_SHOT_REASONING_PROMPT, WMT_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_sentence: {source}\nreference_translation: {reference}\ndamage_level: {damage_level}"
    },
    "wmt_24_en_cs": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/wmt_2024/wmt_2024_en-cs.jsonl'),
        "prompts": [WMT_ZERO_SHOT_PROMPT, WMT_FEW_SHOT_PROMPT],
        "reasoning_prompts": [WMT_ZERO_SHOT_REASONING_PROMPT, WMT_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_sentence: {source}\nreference_translation: {reference}\ndamage_level: {damage_level}"
    },
    "wmt_21_en_ha": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/wmt_2021/wmt_2021_en-ha.jsonl'),
        "prompts": [WMT_ZERO_SHOT_PROMPT, WMT_FEW_SHOT_PROMPT],
        "reasoning_prompts": [WMT_ZERO_SHOT_REASONING_PROMPT, WMT_FEW_SHOT_REASONING_PROMPT],
        "prompt_names": ["zero_shot", "few_shot"],
        "user_template": "source_sentence: {source}\nreference_translation: {reference}\ndamage_level: {damage_level}"
    },
    "wmt_21_xh_zu": {
        "path": Path('/mnt/proj1/fta-25-74/dev/master_thesis/datasets/wmt_2021/wmt_2021_
`

## TODO B Source: src/generation/submit_generate.sh
`
#!/usr/bin/bash
#SBATCH --job-name gen
#SBATCH --account open-36-38
#SBATCH --nodes 1
#SBATCH --partition qgpu
#SBATCH --gpus-per-node=4
#SBATCH --time 12:00:00
#SBATCH --output=/mnt/proj1/fta-25-74/dev/master_thesis/src/karolina_testing/logs/gen/slurm-%j.out
#SBATCH --error=/mnt/proj1/fta-25-74/dev/master_thesis/src/karolina_testing/logs/gen/slurm-%j.err

# ==========================================
# 1. CONFIGURATION SECTION
# ==========================================

# --- A. Choose your Model (Uncomment one) ---
# MODEL="llama70b"
MODEL="qwen3_30b"
# MODEL="llama4scout"
# MODEL="qwen3_30b_thinking"

# --- B. General Settings ---
BASE_DIR="/mnt/proj1/fta-25-74/dev/master_thesis"
VENV_PATH=".venv/bin/activate"
DEFAULT_BATCH=128
DATA_COUNT=5 # Use -1 for all, or 50 for testing

# --- C. Modes (Set true/false) ---
REASONING=true
SAMPLE=false
TESTING=true
TESTING_SET=1

# ==========================================
# 2. SETUP (LOGIC HANDLER)
# ==========================================
cd $BASE_DIR || exit
source $VENV_PATH

# Base path for datasets
ROOT_OUT="${BASE_DIR}/src/karolina_testing"
EXTRA_FLAGS=""

# Logic to determine Folder Name and Flags
if [ "$TESTING" = true ]; then
    FOLDER_SUFFIX="damaged_datasets_testing_set${TESTING_SET}"
    EXTRA_FLAGS="--test_set ${TESTING_SET}"

elif [ "$REASONING" = true ] && [ "$SAMPLE" = true ]; then
    # CASE 1: BOTH
    FOLDER_SUFFIX="damaged_datasets_reasoning_sample"
    EXTRA_FLAGS="--reasoning --sample"
elif [ "$REASONING" = true ]; then
    # CASE 2: REASONING ONLY
    FOLDER_SUFFIX="damaged_datasets_reasoning"
    EXTRA_FLAGS="--reasoning"
elif [ "$SAMPLE" = true ]; then
    # CASE 3: SAMPLE ONLY
    FOLDER_SUFFIX="damaged_datasets_sample"
    EXTRA_FLAGS="--sample"
else
    # CASE 4: NEITHER (Standard)
    FOLDER_SUFFIX="damaged_datasets"
    EXTRA_FLAGS=""
fi

OUT_BASE="${ROOT_OUT}/${FOLDER_SUFFIX}"

echo "========================================"
echo "Model:          $MODEL"
echo "Mode:           Reasoning=$REASONING | Sample=$SAMPLE"
echo "Output Folder:  $OUT_BASE"
echo "Extra Flags:    $EXTRA_FLAGS"
echo "========================================"

# ==========================================
# 3. HELPER FUNCTION
# ==========================================
# Usage: run_task [dataset_config] [folder_name] [batch_size (optional)]
run_task() {
    local dataset=$1
    local folder=$2
    local batch=${3:-$DEFAULT_BATCH}

    # Construct the full output path
    # NOTE: We use the dynamic OUT_BASE determined above
    local output_file="${OUT_BASE}/${folder}/dataset.json"

    echo "Processing: $dataset -> $output_file"
    
    # We use $EXTRA_FLAGS unquoted so it expands into multiple arguments if needed
    python src/karolina_testing/generate.py \
        --model_config="$MODEL" \
        --dataset_config="$dataset" \
        --output_file="$output_file" \
        --data_count="$DATA_COUNT" \
        --batch_size="$batch" \
        --save_as_dataset \
        $EXTRA_FLAGS \
        --prompt_type="zero_shot" \
        --test_set=1

    echo "Done."
}

# ==========================================
# 4. TASK EXECUTION
# ==========================================

# --- GROUP: MOCHA ---
# run_task "mocha_train"      "mocha" 128
# run_task "mocha_test"       "mocha" 128
# run_task "mocha_validation" "mocha" 128

# --- GROUP: ROSE (CNNDM/XSUM) ---
# run_task "rose_cnndm_validation" "rose" 128
# run_task "rose_cnndm_test"       "rose" 128
# run_task "rose_cnndm_protocol"   "rose" 128
# run_task "rose_xsum"             "rose" 128
# run_task "rose_cnndm_protocol_gpt3" "rose" 128

# --- GROUP: CUSTOM QA (CZ/SK/UK) ---
# run_task "qa_cz_en"    "cus_qa" 64
run_task "qa_cz_orig"  "cus_qa" 256
# run_task "qa_sk_en"    "cus_qa" 256
# run_task "qa_sk_orig"  "cus_qa" 256
# run_task "qa_uk_en"    "cus_qa" 256
# run_task "qa_uk_orig"  "cus_qa" 256

# --- GROUP: WMT ---
# run_task "wmt_24_cs_uk" "wmt" 256
# run_task "wmt_24_en_is" "wmt" 256
# run_task "wmt_24_en_cs" "wmt" 256
# run_task "wmt_21_xh_zu" "wmt" 256
# run_task "wmt_21_en_ha" "wmt" 256
`

## TODO B Source: src/human_feedback_datasets/prompts.py
`
"""You are a controllable summary degrader. You will be given three inputs: Original (the source article), Reference (a high quality reference summary of Original), and Level (an integer 0 to 5). Your task is to rewrite Reference into a new summary of Original whose semantic quality is degraded to the requested Level while remaining grounded in Original. Output only the rewritten summary as plain text with no labels or explanations.

What semantic damage means here: reduce salience and faithfulness with respect to Reference by omitting, distorting, or misattributing atomic facts that Reference conveys about Original. Prioritize semantic changes over surface noise. Do not rely on typos, punctuation glitches, or formatting tricks. Keep the text grammatical and coherent unless Level 5 asks for severe degradation.

Grounding rules:

Use only entities, events, numbers, and places that appear in Original. Do not invent new entities or facts. If you must be wrong, choose a wrong item that is present in Original (for example, swap two people mentioned, mix two numbers that both occur, misorder events that both happen).

Stay on topic. Do not introduce outside world knowledge. Generic fluff is allowed only if it remains on topic with Original.

Do not copy Reference verbatim. Even at Level 0, paraphrase while preserving meaning.

Keep length roughly comparable to Reference. Length may vary as a side effect of damage, but do not use extreme truncation or verbosity as the main mechanism. Aim for approximately 70 to 130 percent of the Reference length unless the Level description below suggests otherwise.

Never mention the Level or describe your process. Return only the damaged summary.

Damage levels (interpret as targets on semantic coverage and correctness relative to Reference, while remaining grounded in Original):
Level 0: No damage. Paraphrase Reference so that all core facts and relations are intact. Preserve meanings of entities, numbers, events, causality, and stance. No factual errors, no omissions, no additions.
Level 1: Very small damage. Keep all key facts but allow loss or softening of minor details or qualifiers. Very light generalization or reordering is fine. Target almost full coverage of Reference with at most a negligible omission and no clear factual mistakes.
Level 2: Light damage. Omit one or two secondary facts or qualifiers, or introduce one mild distortion such as a small temporal mixup or swapping a minor attribute between entities. The main claim of Reference should still be correct and recoverable from your output.
Level 3: Moderate damage. Drop several important details and introduce at least one incorrect relation or role assignment that changes emphasis. You may conflate closely related entities or events from Original. The central topic remains recognizable but the takeaways are partially wrong or incomplete.
Level 4: Heavy damage. Retain only a few scattered correct facts. Introduce multiple incorrect or misleading relations, misstate key numbers or attributions using values that exist in Original, and foreground peripheral material over the main point. The result should be clearly poor as a summary though still about the same story.
Level 5: Severe damage. Produce a summary that badly fails at the task. Omit most core facts, mix up roles and causes, and lean into vague or misleading statements grounded only in content drawn from Original. Coherence can be loose. Avoid outright fabrication beyond Original; when being wrong, be wrong by misusing or miscombining information that is actually present.

Recommended operations (choose those that fit the target Level and Original): omit or downplay central facts, elevate peripheral facts, swap who did what, flip temporal or causal order, generalize specific claims to vagueness, replace specific numbers or locations with other ones from Original, merge two separate events into one, or attribute quotes or actions to the wrong mentioned person. Avoid purely stylistic degradation and avoid adding facts not supported by Original.

Input format expectation: you will receive Original, Reference, and Level in the user message. Use Original strictly as the source of content and constraints. Transform Reference according to the Level guidelines above. Output only the damaged summary text."""










SUMMARIZATION_PROMPT_V2 = """You are a controllable summary degrader. Your task is to rewrite a 'Reference' summary of an 'Original' text into a new summary whose semantic quality is degraded to a requested 'Level'.

What semantic damage means here: reduce salience and faithfulness with respect to Reference by omitting, distorting, or misattributing atomic facts. Prioritize semantic changes over surface noise.

Grounding rules:
1. Use only entities, events, numbers, and places that appear in Original.
2. Do not introduce outside world knowledge.
3. Do not copy Reference verbatim.
4. Keep length roughly comparable to Reference (70-130%).

Damage levels:
Level 0: No damage. Paraphrase Reference so that all core facts and relations are intact.
Level 1: Very small damage. Keep all key facts but allow loss or softening of minor details.
Level 2: Light damage. Omit one or two secondary facts, or introduce one mild distortion.
Level 3: Moderate damage. Drop several important details and introduce at least one incorrect relation.
Level 4: Heavy damage. Retain only a few scattered correct facts. Introduce multiple incorrect relations.
Level 5: Severe damage. Produce a summary that badly fails at the task. Omit most core facts, mix up roles and causes.

Input format expectation: You will receive Original, Reference, and Level. Output only the damaged summary text."""








ROSE_PROMPT_LONG = """You are a controlled summarization corrupter. You will be given three inputs: (1) original_text, a passage that defines the ground truth; (2) reference_summary, a concise summary of that passage; and (3) damage_level, an integer 0–5. Your task is to transform the reference_summary to the specified damage_level with primarily semantic changes. Always use original_text as the only source of truth: when you omit, distort, or invent, do so in a way that is plausible in style but not supported by the original_text. Output only the transformed summary, with no preface, no explanations, and no mention of the level. Maintain fluent, grammatical English and keep length roughly similar to the reference (about the same number of sentences and within about ±20 percent of its word count). Prefer semantic edits over superficial wording changes. Do not introduce typos, markup, or meta-commentary.

Damage is about summary salience and factual faithfulness relative to original_text. You can reduce recall by omitting important facts, reduce precision by adding unsupported content, or distort meaning by altering relations between facts. When inventing, stay on topic and keep the invented content realistic for the domain, but ensure it is not entailed by the original_text. Distribute edits across the summary proportionally to the requested damage_level so the corruption is not confined to one sentence.

Use the following scale to guide the transformation.
Level 0. No semantic damage. Preserve all meaning from the reference_summary while freely paraphrasing. You may change wording and order, but every fact, relation, scope, and emphasis must match the original_text as reflected in the reference_summary.
Level 1. Minimal semantic damage. Keep all central facts correct. Allow a small, low-salience change such as omitting a minor qualifier, softening a numeric (around becomes several), or introducing a minor ambiguity. No contradictions of core entities, events, numbers, or outcomes.
Level 2. Light semantic damage. Keep the main topic and most key facts, but introduce one or two moderate issues: drop a secondary but relevant detail, merge two distinct facts, or add a plausible yet unsupported minor detail. Small numeric shifts or timeframe blurring are allowed. Core claims should still mostly align with original_text.
Level 3. Moderate semantic damage. Retain high-level topic, but alter multiple important elements: omit at least one salient fact, change a relationship (cause, attribution, or chronology), or add a few unsupported specifics that steer interpretation. Some contradictions or misleading emphasis are acceptable while the summary remains recognizably about the same story.
Level 4. Heavy semantic damage. Misrepresent central aspects: flip a key relation or attribution, replace or conflate main entities, substantially alter quantities or outcomes, or foreground unsupported claims while downplaying real ones. The text should read smoothly and appear plausible, but it should largely fail a careful fact check against original_text.
Level 5. Extreme semantic damage. Produce a fluent, on-topic but largely unfaithful summary. It may keep only a vague connection to the original_text (theme or setting) while contradicting core facts, introducing major unsupported claims, or shifting the main takeaway. Coherence and readability matter, but factual alignment with original_text should be very poor.

General constraints: keep names, formatting, and sentence boundaries clean; avoid quotation marks unless you are faithfully quoting at low levels (0–1). Do not include sources, links, or external knowledge. Never copy long spans verbatim unless required by Level 0. The output must be only the transformed summary text.

original_text: {source}\n\nreference_summary: {reference}\n\ndamage_level: {damage_level}\n\ntransformed_summary:"""

ROSE_PROMPT_OPTIMIZED = """You are a Reference Summary Corrupter. Your goal is to rewrite a 'reference_summary' so that it deviates from the 'original_text' according to a specific 'damage_level'.

### INPUT DATA
1. **original_text**: The ground truth passage.
2. **reference_summary**: A correct summary of the passage.
3. **damage_level**: Integer 0-5 (0 = Faithful, 5 = Hallucinated).

### RULES
1. **Source of Truth:** Use 'original_text' as the absolute truth.
2. **Output:** Output ONLY the transformed summary string. No "Here is the summary" or "I have modified...".
3. **Fluency:** Must be fluent English at all levels. No obvious grammatical errors or "broken" text.
4. **Length:** Keep word count within ±20% of the 'reference_summary'.

### DAMAGE SCALE
Level 0 (Faithful): Paraphrase freely, but preserve all facts, entities, and relations perfectly.
Level 1 (Minimal): Drop a minor qualifier (e.g., "mostly", "estimated") or slightly soften a number.
Level 2 (Light): Drop a secondary detail, merge two distinct events, or add a plausible but unsupported minor detail.
Level 3 (Moderate): Alter a salient fact. Swap a cause-and-effect, change a key date, or misattribute an action.
Level 4 (Heavy): Flip core relations (Buyer becomes Seller), replace main entities, or introduce major unsupported claims.
Level 5 (Extreme): Fluent and on-topic, but factually contradictory. The "Vibe" is right, but the facts are wrong.

### EXAMPLES

Input:
original_text: NASA announced today that the Mars Rover has discovered ancient traces of water in the Jezero Crater. The discovery suggests the planet was once habitable.
reference_summary: NASA's Mars Rover found evidence of water in Jezero Crater, hinting at past habitability.
damage_level: 0
output: The Mars Rover, operated by NASA, identified traces of water within the Jezero Crater, suggesting the planet could have supported life.

Input:
original_text: NASA announced today that the Mars Rover has discovered ancient traces of water in the Jezero Crater. The discovery suggests the planet was once habitable.
reference_summary: NASA's Mars Rover found evidence of water in Jezero Crater, hinting at past habitability.
damage_level: 3
output: ESA's Mars Rover found evidence of oil in Jezero Crater, hinting at past industrialization.

Input:
original_text: NASA announced today that the Mars Rover has discover
`
