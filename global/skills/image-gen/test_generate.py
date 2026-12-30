"""Self-check of the LoRA option: python3 test_generate.py"""
from generate import with_loras

assert with_loras("A cat.", []) == "A cat."
assert with_loras("A cat.", ["/l/a.safetensors:0.85", "/l/b.safetensors"]) == (
    'A cat. <sd_cpp_extra_args>{"lora": [{"path": "/l/a.safetensors", "multiplier": 0.85}, '
    '{"path": "/l/b.safetensors", "multiplier": 1.0}]}</sd_cpp_extra_args>')
for prompt, lora in (("A cat.", "/l/a.safetensors:strong"), ("<sd_cpp_extra_args>{}</sd_cpp_extra_args>", "/l/a")):
    try:
        with_loras(prompt, [lora])
    except SystemExit:
        continue
    raise AssertionError(lora)
print("ok")
