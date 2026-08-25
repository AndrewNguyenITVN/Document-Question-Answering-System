# B3.0 Evidence-aware Oracle Reader

Independent diagnostic comparing the frozen joint Direct-32 reader, a fair Direct-Control-64 run, and per-page structured evidence extraction followed by text-only synthesis.

Fixed primary configuration: Qwen2.5-VL-3B NF4, 512 visual tokens/page, extraction 128 tokens, Direct-Control and synthesis 64 tokens, deterministic decoding. The 37-sample audited Oracle population and page images are immutable B1 inputs.

This milestone does not run retrieval or implement an agent.

