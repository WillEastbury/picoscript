"""Keep the standalone compiler's hook symbols aligned with the PIOS ABI."""

from picoscript_lang import HOST_HOOK_CODES, NAMESPACE_MAP
from pico_module import hook_table_version
from picoscript import decode_instruction
from picoscript_cfront import compile_c
from picoscript_il import lower_to_bytecode_safe


def test_pios_hook_table_matches_kernel_abi():
    # Generated PIOS capsules carry this content hash and the kernel rejects
    # modules whose hook table does not match.
    assert hook_table_version() == 0xB20F41C3


def test_pios_model_and_xmx_hooks_are_compiler_symbols():
    expected = {
        ("Span", "Set"): 0x0109,
        ("Model", "Open"): 0x0520,
        ("Model", "Prepare"): 0x0521,
        ("Model", "Run"): 0x0522,
        ("Model", "Register"): 0x0526,
        ("Tensor", "MatVecPinned"): 0x03EA,
        ("Tensor", "SelectedBackend"): 0x03EB,
        ("ExecSched", "Submit"): 0x03EC,
    }
    for key, code in expected.items():
        namespace, method = key
        assert HOST_HOOK_CODES[key] == code
        assert method in NAMESPACE_MAP[namespace]


def test_every_pios_hook_has_a_compiler_namespace_symbol():
    assert all(method in NAMESPACE_MAP.get(namespace, {})
               for namespace, method in HOST_HOOK_CODES)


def test_pios_model_and_xmx_calls_lower_to_their_hook_ids():
    model_words = lower_to_bytecode_safe(
        compile_c("int id=1; int model=Model.Open(id);")
    )
    model_call = next(decode_instruction(word) for word in model_words
                      if decode_instruction(word)["imm16"] == 0x6520)
    assert model_call["rs1"] == 1

    tensor_words = lower_to_bytecode_safe(
        compile_c("int weights=1; int input=2; int out=Tensor.MatVecPinned(weights,input);")
    )
    tensor_call = next(decode_instruction(word) for word in tensor_words
                       if decode_instruction(word)["imm16"] == 0x63EA)
    assert (tensor_call["rs1"], tensor_call["rs2"]) == (1, 2)
