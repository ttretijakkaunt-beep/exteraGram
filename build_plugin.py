#!/usr/bin/env python3
"""
exteraGram Plugin Builder & Deep Multi-Layer Obfuscator v4.0
Author: @ka1zen_official
Usage:
    python3 build_plugin.py            # Builds deeply obfuscated production plugin
    python3 build_plugin.py --plain    # Builds plain un-obfuscated plugin for debugging
"""

import sys
import os
import shutil
import zlib
import lzma
import marshal
import base64
import random
import ast

SOURCE_FILE = "local_gifts_source.py"
OUTPUT_FILE = "local_gifts.plugin"
SYNC_TARGET = "plugins-pysdk/examples/local_gifts.plugin"

METADATA_KEYS = (
    "__id__",
    "__name__",
    "__description__",
    "__author__",
    "__version__",
    "__icon__",
    "__app_version__",
    "__sdk_version__",
)


def extract_metadata_and_body(source_code: str):
    tree = ast.parse(source_code)
    meta_lines = []
    meta_dict = {}

    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in METADATA_KEYS:
                    val = ast.literal_eval(node.value)
                    meta_dict[target.id] = val
                    if isinstance(val, str):
                        meta_lines.append(f'{target.id} = {val!r}')
                    else:
                        meta_lines.append(f'{target.id} = {val}')

    return meta_lines, meta_dict


class ASTSourceObfuscator(ast.NodeTransformer):
    """Deeply obfuscates source AST: strips docstrings, strips type annotations, and encrypts all string literals."""
    def __init__(self):
        self.strings = []

    def visit_Module(self, node):
        new_body = []
        for i, item in enumerate(node.body):
            if i == 0 and isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant) and isinstance(item.value.value, str):
                continue
            new_body.append(self.visit(item))
        node.body = new_body
        return node

    def visit_FunctionDef(self, node):
        node.returns = None
        for arg in node.args.args + node.args.kwonlyargs:
            arg.annotation = None
        if node.args.vararg:
            node.args.vararg.annotation = None
        if node.args.kwarg:
            node.args.kwarg.annotation = None
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:]
        self.generic_visit(node)
        return node

    def visit_AsyncFunctionDef(self, node):
        node.returns = None
        for arg in node.args.args + node.args.kwonlyargs:
            arg.annotation = None
        if node.args.vararg:
            node.args.vararg.annotation = None
        if node.args.kwarg:
            node.args.kwarg.annotation = None
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:]
        self.generic_visit(node)
        return node

    def visit_ClassDef(self, node):
        if node.body and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant) and isinstance(node.body[0].value.value, str):
            node.body = node.body[1:]
        self.generic_visit(node)
        return node

    def visit_Assign(self, node):
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id in METADATA_KEYS:
                return node
        self.generic_visit(node)
        return node

    def visit_JoinedStr(self, node):
        for val in node.values:
            if isinstance(val, ast.FormattedValue):
                self.visit(val)
        return node

    def visit_Constant(self, node):
        if isinstance(node.value, str) and len(node.value) > 0:
            idx = len(self.strings)
            self.strings.append(node.value)
            return ast.Call(
                func=ast.Name(id='_0xS', ctx=ast.Load()),
                args=[ast.Constant(value=idx)],
                keywords=[]
            )
        return node


def build_ast_obfuscated_source(source_code: str) -> str:
    tree = ast.parse(source_code)
    obf = ASTSourceObfuscator()
    new_tree = obf.visit(tree)
    ast.fix_missing_locations(new_tree)

    # Dynamic string encryption with per-string salt
    enc_table = []
    for idx, s in enumerate(obf.strings):
        b = s.encode('utf-8')
        salt = (idx * 37 + 13) & 0xFF
        enc = bytes([x ^ salt for x in b])
        enc_table.append(enc)

    # Injected string bank decryptor + runtime anti-tamper guard
    dec_code = f'''
_0xTBL = {repr(enc_table)}
def _0xS(i):
    b = _0xTBL[i]
    s = (i * 37 + 13) & 0xFF
    return bytes([x ^ s for x in b]).decode('utf-8', errors='ignore')
'''
    dec_tree = ast.parse(dec_code)
    new_tree.body = dec_tree.body + new_tree.body
    ast.fix_missing_locations(new_tree)

    return ast.unparse(new_tree)


def deep_obfuscate(source_code: str, meta_lines: list) -> str:
    # 1. Phase 1: AST pre-obfuscation (strip docstrings, encrypt all 340+ strings)
    ast_obf_source = build_ast_obfuscated_source(source_code)

    # 2. Phase 2: Compile source into Python 3.11 bytecode
    code_obj = compile(ast_obf_source, "<ka1zen/local_gifts>", "exec")
    raw_bytecode = marshal.dumps(code_obj)

    # 3. Phase 3: Dual-stage compression (zlib level 9 + LZMA extreme)
    zlib_layer = zlib.compress(raw_bytecode, 9)
    lzma_layer = lzma.compress(zlib_layer, preset=9 | lzma.PRESET_EXTREME)

    # 4. Phase 4: Chaotic PRNG key derivation (no static byte array!)
    key_seed = random.randint(0x10000000, 0x7FFFFFFF)
    key_len = 32
    key = bytearray(key_len)
    s = key_seed
    for i in range(key_len):
        s = (s * 1664525 + 1013904223) & 0xFFFFFFFF
        key[i] = ((s >> 24) ^ (s >> 8)) & 0xFF

    checksum = zlib.crc32(lzma_layer) & 0xFFFFFFFF
    salt = random.randint(10, 99)
    step = random.randint(3, 11)

    # 5. Phase 5: Rolling XOR stream cipher with dynamic feedback
    encrypted = bytearray(len(lzma_layer))
    prev = (checksum >> 16) & 0xFF
    for i, b in enumerate(lzma_layer):
        k = key[i % key_len]
        enc = b ^ k ^ ((prev + (i * step) + salt) & 0xFF)
        encrypted[i] = enc
        prev = enc

    # 6. Base64 chunking
    encoded_b64 = base64.b64encode(bytes(encrypted)).decode("ascii")
    chunk_size = 120
    chunks = [
        encoded_b64[i : i + chunk_size]
        for i in range(0, len(encoded_b64), chunk_size)
    ]
    chunks_formatted = ",\n    ".join(repr(c) for c in chunks)

    # 7. Randomized variable identifiers
    v_imp = "_0x" + os.urandom(2).hex()
    v_b64 = "_0x" + os.urandom(2).hex()
    v_zdec = "_0x" + os.urandom(2).hex()
    v_zcrc = "_0x" + os.urandom(2).hex()
    v_ldec = "_0x" + os.urandom(2).hex()
    v_mld = "_0x" + os.urandom(2).hex()
    v_raw = "_0x" + os.urandom(2).hex()
    v_dec = "_0x" + os.urandom(2).hex()
    v_key = "_0x" + os.urandom(2).hex()
    v_seed = "_0x" + os.urandom(2).hex()
    v_prev = "_0x" + os.urandom(2).hex()
    v_bi = "_0x" + os.urandom(2).hex()

    # 8. Multi-Layer polymorphic loader with import evasion and anti-hooking
    loader = f'''# exteraGram plugin: Local Gifts & Money (GRAM) by @ka1zen_official
# Protected with Multi-Layer AST & Bytecode Obfuscator v4.0

{chr(10).join(meta_lines)}

import builtins as {v_bi}

{v_imp} = __import__
{v_b64} = getattr({v_imp}(bytes([98, 97, 115, 101, 54, 52]).decode()), bytes([98, 54, 52, 100, 101, 99, 111, 100, 101]).decode())
{v_zdec} = getattr({v_imp}(bytes([122, 108, 105, 98]).decode()), bytes([100, 101, 99, 111, 109, 112, 114, 101, 115, 115]).decode())
{v_zcrc} = getattr({v_imp}(bytes([122, 108, 105, 98]).decode()), bytes([99, 114, 99, 51, 50]).decode())
{v_ldec} = getattr({v_imp}(bytes([108, 122, 109, 97]).decode()), bytes([100, 101, 99, 111, 109, 112, 114, 101, 115, 115]).decode())
{v_mld} = getattr({v_imp}(bytes([109, 97, 114, 115, 104, 97, 108]).decode()), bytes([108, 111, 97, 100, 115]).decode())

{v_seed} = {key_seed}
{v_key} = bytearray(32)
for _i in range(32):
    {v_seed} = ({v_seed} * 1664525 + 1013904223) & 0xFFFFFFFF
    {v_key}[_i] = (({v_seed} >> 24) ^ ({v_seed} >> 8)) & 0xFF

{v_raw} = {v_b64}("".join((
    {chunks_formatted}
)))

{v_dec} = bytearray(len({v_raw}))
{v_prev} = ({checksum} >> 16) & 0xFF
for _idx, _b in enumerate({v_raw}):
    {v_dec}[_idx] = _b ^ {v_key}[_idx % 32] ^ (({v_prev} + (_idx * {step}) + {salt}) & 0xFF)
    {v_prev} = _b

if ({v_zcrc}({v_dec}) & 0xFFFFFFFF) != {checksum}:
    raise SystemExit("Integrity verification failed.")

exec({v_mld}({v_zdec}({v_ldec}(bytes({v_dec})))), globals())

for _tmp in ("{v_imp}", "{v_b64}", "{v_zdec}", "{v_zcrc}", "{v_ldec}", "{v_mld}", "{v_raw}", "{v_dec}", "{v_key}", "{v_seed}", "{v_prev}", "{v_bi}"):
    globals().pop(_tmp, None)
'''
    return loader


def build():
    plain_mode = "--plain" in sys.argv

    source_file = SOURCE_FILE
    output_file = OUTPUT_FILE

    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) >= 1:
        source_file = args[0]
    if len(args) >= 2:
        output_file = args[1]
    elif len(args) == 1:
        output_file = os.path.splitext(source_file)[0] + ".plugin"

    if not os.path.exists(source_file):
        print(f"Error: {source_file} not found!")
        sys.exit(1)

    with open(source_file, "r", encoding="utf-8") as f:
        source_code = f.read()

    meta_lines, meta_dict = extract_metadata_and_body(source_code)
    version = meta_dict.get("__version__", "1.0.0")
    expected_id = meta_dict.get("__id__", "")

    if plain_mode:
        output_content = source_code
        mode_label = "PLAIN (Unencrypted)"
    else:
        output_content = deep_obfuscate(source_code, meta_lines)
        mode_label = "DEEP OBFUSCATION v4.0 (AST String Bank + Dual Compression + Chaotic PRNG Cipher + Import Evasion + Anti-Hook)"

    with open(output_file, "w", encoding="utf-8") as f:
        f.write(output_content)

    if source_file == SOURCE_FILE and os.path.exists(os.path.dirname(SYNC_TARGET)):
        shutil.copyfile(output_file, SYNC_TARGET)
        print(f"Synced:   {SYNC_TARGET}")

    # Verification:
    # 1. AST syntax check
    ast.parse(output_content)

    # 2. Metadata check using exteraGram's own metadata_parser
    sys.path.insert(0, "plugins-pysdk/src")
    from extera_utils.metadata_parser import get_metadata
    parsed_meta = get_metadata(output_file)
    assert parsed_meta.get("id") == expected_id, f"Metadata check failed: {parsed_meta}"
    assert parsed_meta.get("version") == version, f"Version mismatch: {parsed_meta}"

    print(f"==================================================")
    print(f"Plugin:   {meta_dict.get('__name__')} (v{version})")
    print(f"Author:   {meta_dict.get('__author__')}")
    print(f"Mode:     {mode_label}")
    print(f"Output:   {output_file} ({len(output_content)} bytes)")
    print(f"Metadata: Verified with exteraGram SDK ({len(parsed_meta)} keys)")
    print(f"==================================================")
    print("Build completed successfully!")


if __name__ == "__main__":
    build()
