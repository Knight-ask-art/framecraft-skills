# 交接声明离线自检

本目录的 `host-intent.json` 和 `interface-observation.json` 仅用于说明宿主意图和接口观察记录的区别。本预览包不提供把它们自动编译成请求的工具，下面的命令也不读取这两个文件。

在已安装依赖的 `lighting-design` 或 `gpt-image-26-sunburst` 技能根目录，检查 [合成茶具场景](../examples/README.md) 已有的交接、能力、编译和未提交记录：

```sh
python scripts/handoff_contract.py check-execution assets/handoff-v2/examples/handoff.json assets/handoff-v2/examples/capability.json assets/handoff-v2/examples/compile.json assets/handoff-v2/examples/not-submitted.json --text assets/handoff-v2/examples/compiled.txt
```

预期结果与 [checks.json](../examples/checks.json) 的 `execution` 一致：`status` 为 `execution_declaration_checked`、`trace` 为 `unverifiable`、`controlled_candidate` 为 `false`。这里仅核对声明的一致性；语义审查仍在等待中，没有发起生成、核实模型能力或验收图像。请勿将示例当成用户授权或实际生成请求。
