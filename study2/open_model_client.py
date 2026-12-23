"""Open-weight language model in the role of the decision model (exploratory comparison, not pre-registered).

The client answers the same request the decision model receives (plant state and three questions: preferred action,
cause class, operator needed) and returns the same answer structure, so the controller, the gate and the logging are
unchanged. For each question the model reads the instructions, the state and the lettered options in one forward pass and
the answer is taken from the next-token scores of the option letters: the choice is the letter with the highest score and the reported probabilities are
the softmax over the option letters. Nothing is sampled. GPU arithmetic is not bit-reproducible, so a repeated pass can
still give another choice when two options score almost the same.

Model: Qwen/Qwen3-4B-Instruct-2507 (Apache-2.0), loaded with 4-bit NF4 quantisation (bitsandbytes) on one GPU. The arithmetic
runs in bfloat16. In a first run with float16, forward passes occasionally returned non-finite scores (5 of about 3,400
passes of the yes/no question); such a pass is treated as a failed computation and repeated (at most three times), as failed
calls of the decision model are.
"""
from __future__ import annotations

import hashlib
import json
import os

MODEL_ID = "Qwen/Qwen3-4B-Instruct-2507"
MODEL_DIR = os.environ.get("OPEN_MODEL_DIR", MODEL_ID)
LABEL = MODEL_ID + " (4-bit NF4)"
COMPUTE_DTYPE = os.environ.get("OPEN_MODEL_COMPUTE_DTYPE", "bfloat16")
MAX_RETRIES = 3
OPTION_ORDER = os.environ.get("OPEN_MODEL_OPTION_ORDER", "given")   # "reversed": options are lettered in reverse order (control for letter bias)
STATS = {"passes": 0, "non_finite_passes": 0}
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
SYSTEM = ("You are the decision component of a factory operations center. You receive the current plant state as JSON. "
          "All numbers in it were computed by the plant program; do not recompute them. "
          "Answer the question with the letter of exactly one option and nothing else.")
SHARED_CACHE: dict = {}
_M: dict = {}


def request_hash(req: dict) -> str:
    return hashlib.sha256(json.dumps(req, sort_keys=True, default=str).encode()).hexdigest()[:20]


def _load():
    if not _M:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
        tok = AutoTokenizer.from_pretrained(MODEL_DIR)
        q = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=getattr(torch, COMPUTE_DTYPE))
        model = AutoModelForCausalLM.from_pretrained(MODEL_DIR, quantization_config=q, device_map={"": 0})
        model.eval()
        ids = []
        for ch in LETTERS:
            t = tok.encode(ch, add_special_tokens=False)
            assert len(t) == 1, f"option letter {ch} is not one token"
            ids.append(t[0])
        _M.update(torch=torch, tok=tok, model=model, letter_ids=ids)
    return _M


def _prompts(req: dict) -> list[tuple[str, list[str], str]]:
    """One prompt per question: the plant state, then the question with its lettered options."""
    state = json.dumps(req["state"], ensure_ascii=False)
    out = []
    for name, q in req["questions"].items():
        if q["type"] == "choice":
            keys = list(q["criteria"])[::-1] if OPTION_ORDER == "reversed" else list(q["criteria"])
            opts = "\n".join(f"{LETTERS[i]}. {k}: {q['criteria'][k]}" for i, k in enumerate(keys))
        else:                                   # yes/no question answered as a probability of "yes"
            keys = ["NO", "YES"] if OPTION_ORDER == "reversed" else ["YES", "NO"]
            opts = "\n".join(f"{LETTERS[i]}. {k}" for i, k in enumerate(keys))
        user = f"PLANT STATE:\n{state}\n\nQUESTION ({name}): {q['instructions']}\nOPTIONS:\n{opts}\n\nAnswer with one letter."
        out.append((name, keys, user))
    return out


def answer(req: dict) -> dict:
    m = _load(); torch, tok, model = m["torch"], m["tok"], m["model"]
    answers, n_in = {}, 0
    with torch.inference_mode():
        for name, keys, user in _prompts(req):
            text = tok.apply_chat_template([{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}], tokenize=False, add_generation_prompt=True)
            ids = tok(text, add_special_tokens=False, return_tensors="pt").input_ids.to(model.device); n_in += ids.shape[1]
            for attempt in range(MAX_RETRIES + 1):          # a pass with non-finite scores is a failed computation and is repeated
                sc = model(ids).logits[0, -1, m["letter_ids"][:len(keys)]].float()
                if bool(torch.isfinite(sc).all()):
                    break
                STATS["non_finite_passes"] += 1
            else:
                raise RuntimeError(f"non-finite scores for question {name}")
            STATS["passes"] += attempt + 1
            p = torch.softmax(sc, dim=0).tolist()
            if req["questions"][name]["type"] == "choice":
                probs = {k: round(v, 4) for k, v in zip(keys, p)}
                answers[name] = dict(type="choice", choice=keys[max(range(len(keys)), key=lambda i: p[i])], probabilities=probs)
            else:
                answers[name] = dict(type="noul", noul=round(p[keys.index("YES")], 4))
    return dict(answers=answers, model=LABEL, usage=dict(input_tokens=int(n_in), output_tokens=0))


class OpenModelClient:
    """Drop-in for the decision-model client: same constructor arguments, same decide(request) -> answer body."""
    provider = "OPEN_MODEL"

    def __init__(self, budget=None, timeout_s: float = 0.0, max_retries: int = 0, cache: dict | None = None, transport=None):
        # The request carries the same model field as in the decision-model runs, so that identical plant situations give
        # identical request hashes in both data sets. The field is not shown to the open model.
        self.model = os.environ.get("JEV_MODEL", "jev-1.13.0")
        self.cache = cache if cache is not None else SHARED_CACHE

    def decide(self, req: dict) -> dict:
        h = request_hash(req)
        if h in self.cache:
            return dict(self.cache[h], _cached=True)
        body = answer(req)
        self.cache[h] = body
        return body
