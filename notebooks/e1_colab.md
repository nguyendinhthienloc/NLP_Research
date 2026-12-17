# E1 on Colab: GPU metrics (BERTScore, COMET, BLEURT)

**Alternative path.** On Nov 28 the 12 neural configs were run locally on the RTX 5060 instead
(`scripts/e1_score_gpu.py` + `scripts/e1_score_bleurt_torch.py` in `envs/eval-torch` with the CUDA 12.8 build).
Use this guide on a machine without a suitable GPU. Expected time on an L4: well under 3 hours in total.

## 1. Make the bundle (local)

```powershell
uv run --project envs/eval-torch python -I scripts/e1_bundle.py make
```

Upload `build/e1_gpu_bundle.zip` to `MyDrive/e1/` in Google Drive.

## 2. Colab: BERTScore and COMET

Runtime → Change runtime type → **L4 GPU**. Keep the browser tab open: Colab Pro stops when it closes.
Work happens inside Drive, so finished configs survive a disconnect; rerunning a cell skips them.

```python
from google.colab import drive; drive.mount('/content/drive')
%cd /content/drive/MyDrive/e1
!unzip -o -q e1_gpu_bundle.zip
!pip install -q -e . bert-score==0.3.13 unbabel-comet==2.2.4 pyarrow pandas pyyaml
```

If pip reports that NumPy or other packages changed, use Runtime → Restart session, then re-run the `%cd` line only.

```python
# smoke test first: 200 texts, nothing is saved
!python scripts/e1_score_gpu.py --limit 200
# full run (~45k texts x 8 configs); resumable
!python scripts/e1_score_gpu.py
```

## 3. Colab: BLEURT (TensorFlow, original implementation)

```python
!python -c "import tensorflow" 2>/dev/null || pip install -q tensorflow
!pip install -q git+https://github.com/google-research/bleurt.git
!python scripts/e1_score_bleurt.py --limit 200
!python scripts/e1_score_bleurt.py
```

`bleurt-large-512` is the slowest. If time is short, run the other three first:
`--checkpoints bleurt-tiny-128 bleurt-base-512 BLEURT-20-D12`.

## 4. Bring the scores back (local)

```python
!zip -r -q e1_gpu_scores.zip data/interim/e1/scores
```

Download `e1_gpu_scores.zip` from Drive, then:

```powershell
uv run --project envs/eval-torch python -I scripts/e1_bundle.py import $HOME\Downloads\e1_gpu_scores.zip
uv run --project envs/eval-torch python -I scripts/e1_analyze.py
```

The import refuses files whose text IDs don't match the local `texts.parquet`.
