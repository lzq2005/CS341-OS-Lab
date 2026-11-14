# Member 1 Week 2：S3-FIFO 复验材料

本目录保留 2026 年 11 月 14 日 Ubuntu 实跑的 [对照表](evidence/comparison.csv)、编译日志和三个 Small 比例的模拟日志。六组都统计了 10,000 条请求。C 与 Python 的总未命中率最大相差 0.21 个百分点。 [完整验证记录](../../docs/member1_week2_validation.md)

## 在 Ubuntu 复验

从小组仓库根目录执行。准备过程需要 Python 3.10+，编译需要 C/C++ 工具链、CMake、pkg-config 和 GLib 开发库。原始编译日志记录了 GCC/G++ 15.2.0、GLib 2.88.0 和 Linux x86_64。生成输入和 Python 基准的脚本已用 Windows Python 3.13.15 核验。原始 Ubuntu 日志未记录汇总脚本的 Python 小版本。

```bash
sudo apt update
sudo apt install -y build-essential cmake pkg-config libglib2.0-dev python3 curl

workdir="$(mktemp -d)"
curl -fL https://codeload.github.com/Thesys-lab/sosp23-s3fifo/zip/6bc49d9630572721b41cd08adfa982775f3cb1de \
  -o "$workdir/author.zip"
python3 -B experiments/member1-week2-libcachesim/prepare_inputs.py \
  "$workdir/author.zip" "$workdir/run"
bash "$workdir/run/run.sh"
```

有作者 ZIP 时可以直接传入本地文件。准备脚本校验 ZIP 的提交标识和源码内容，从其中的 `libCacheSim/data/twitter_cluster52.csv` 取前 10,000 条请求，保留时间戳和对象 ID，大小设为 1。生成的 `oracleGeneral` 轨迹 SHA-256 为 `f55b9a1d6c3d7194c4364b0fc0725175fe63c1cdbde089306e46a113dcb82cc2`。脚本还会重新计算 Python 基准，核对已记录的哈希。源 ZIP 和轨迹按需生成。

`run.sh` 是原始实跑脚本。它先核对输入清单，再编译作者源码，使用零预热分别跑 5%、10%、20% Small 比例，每次传入容量 100 和 500。任何编译或运行命令失败都会停止。最终 `compare.py` 检查每个配置的请求数，以及统一对象大小后对象与字节未命中率是否一致，然后在输出的 `results.*` 目录写入 `comparison.csv`。

如只想核对已上传的原始日志，在完成 `prepare_inputs.py` 后可运行：

```bash
cp -r experiments/member1-week2-libcachesim/evidence "$workdir/check"
python3 -B experiments/member1-week2-libcachesim/compare.py \
  "$workdir/run/python-results.csv" "$workdir/check"
diff -u experiments/member1-week2-libcachesim/evidence/comparison.csv \
  "$workdir/check/comparison.csv"
```
