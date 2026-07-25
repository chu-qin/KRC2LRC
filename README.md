# KRC2LRC - 酷狗歌词转换工具

将酷狗音乐加密歌词文件（`.krc`）转换为标准歌词文件（`.lrc`），供本地音乐播放器加载显示。

## 快速开始

### 环境要求

- Python 3.7+

### 使用方法

#### 方式一：交互菜单（推荐）

双击脚本或在终端运行：

```bash
python krc2lrc.py
```

无参数运行会显示菜单，按提示操作：

```
========================================
    酷狗 KRC → LRC 歌词转换工具
========================================
[1] 转换单个 KRC 文件
[2] 批量转换当前目录下所有 KRC 文件
[3] 批量转换指定目录下所有 KRC 文件
[4] 查看帮助
[0] 退出
========================================
```

#### 方式二：命令行

```bash
# 转换单个文件
python krc2lrc.py song.krc

# 转换多个文件
python krc2lrc.py a.krc b.krc c.krc

# 指定输出目录
python krc2lrc.py song.krc -o ./lrc_output

# 批量转换当前目录
python krc2lrc.py -b .

# 批量转换 + 递归子目录
python krc2lrc.py -b . -r

# 保留中间解码文件
python krc2lrc.py song.krc --keep-decode
```

#### 方式三：拖拽转换

将 `.krc` 文件直接拖到 `krc2lrc.py` 脚本图标上，即可在同目录生成 `.lrc` 文件。

### 命令行选项

| 选项 | 说明 |
|------|------|
| `-o, --output DIR` | 指定 LRC 输出目录（默认与源文件同目录） |
| `-b, --batch DIR` | 批量扫描并转换指定目录下的所有 `.krc` 文件 |
| `-r, --recursive` | 递归扫描子目录（配合 `-b` 使用） |
| `--keep-decode` | 保留中间解码的文本文件（调试用） |

## 工作原理

KRC 是酷狗音乐的加密歌词格式，经过两层处理：

1. **解密** — 跳过 4 字节头部，用 XOR 密钥解密，再 zlib 解压
2. **格式转换** — 将 `[timestamp,duration]<0,0,0>lyric<start,duration,0>text` 转为标准 `[mm:ss.xx]lyric text`

## 文件命名规则

转换后的 LRC 文件名会自动从 KRC 文件名中提取「歌手 - 歌名」，例如：

```
Alvaro Soler - Sofia-65ad65f9...00000000.krc
                ↓
Alvaro Soler - Sofia.lrc
```

如果同名文件已存在，会自动追加序号 `(1)`、`(2)` 避免覆盖。

## 批量处理建议

如果你有大量 KRC 文件需要转换，建议：

```bash
# 将所有 .krc 文件集中到一个目录，然后：
python krc2lrc.py -b ./krc_files -o ./lrc_files
```

批量转换时会显示进度条 `[N/总数]`，并最终统计成功/失败数量。单个文件出错不会中断整个批处理。

## 许可

MIT License
