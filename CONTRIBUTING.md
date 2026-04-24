# 🚀 Team GitHub Collaboration Guide

Hello 各位组员！为了确保我们这个 CA6123 课程大作业稳定推进，避免互相覆盖代码引发“血案”，这是我们团队的 **Git 协作与工作流指南**。

请大家在开始写你的 Agent 代码之前，花 3 分钟阅读完这份指南。

---

## 🛑 唯一的一条铁律（Golden Rule）

**永远不要直接把代码提交（push）到 `main` 分支！**

所有的开发必须在自己的**独立分支（Feature Branch）**上进行，最后通过提 **Pull Request (PR)** 的方式合并回主干（`main`）。由于我们 4 个人负责不同的 Agent 模块，只要大家遵守这套流程，我们的代码**几乎不可能产生冲突**。

---

## 👣 组员日常的 Github 使用流程 (The Daily Workflow)

### Step 1: 每天搬砖前最重要的一步 —— 拉取最新代码

在开始今天的工作前，永远先切回主干，拉取下其他同学昨晚合并上线的最新代码。

```bash
# 切换回主分支
git checkout main

# 获取项目最新的代码
git pull origin main
```

### Step 2: 基于最新的主支，创建你今天的“工作间” (创建分支)

假设你要开发 Scout 的相关功能，你可以用你的名字加上具体功能作为分支名：

```bash
# -b 代表创建并直接切换到这个新分支
git checkout -b <你的名字/你要做的功能>
# 举例：
git checkout -b john/scout-api-integration
```

现在，你进入了绝对安全的独立空间，随便你怎么改代码，即使改坏了也不会影响别人！你可以开始愉快地写代码了。

### Step 3: 保存你的进度 (Add & Commit)

写了几个小时，代码跑通了，你要把进度记录下来：

```bash
# 查看你今天改了哪些文件 (红色的是没被记录的)
git status

# 把所有修改过的文件放进候车室
git add .
# 如果你只想放某个文件： git add src/agent_system/scout/agent.py

# 开车！写一句清晰的“提交说明”，告诉大家你干了什么
git commit -m "feat: 完成了 Scout Agent 从 arxiv 获取论文的工具"
```
*(提示：`feat:` 代表新功能，`fix:` 代表修bug，`docs:` 代表改文档)*

### Step 4: 把分支推送到云端 (Push)

代码目前还在你的本地电脑里，你需要把它传送到 GitHub 云仓：

```bash
# 把你的独立分支远程推送到 origin (不要推main!)
git push origin <你的分支名>
# 举例：
git push origin john/scout-api-integration
```

### Step 5: 发起合并请求 (Submit a Pull Request)

1. 打开该项目的 GitHub 网站。
2. 网站会非常智能地弹出一个黄颜色的提示小条说 *"john/scout-api-integration had recent pushes"*。
3. 点击旁边的绿色按钮 **Compare & pull request**。
4. 确认一下没有代码冲突，简单写写你在这个分支里做了什么，然后点击 **Create pull request**。
5. （可选）发微信群告诉大家：“我提 PR 啦，麻烦帮忙看一下并 Merge！”

---

## ⚕️ 紧急救援：一些最常碰到的问题解决

**Q: 糟糕，我还没拉最新代码，也不小心在 main 分支上写了代码，怎么办？！**
**A: 别慌，别用 commit。先把代码隐藏起来：**
```bash
git stash             # 把你现在的代码放进口袋藏起来
git pull origin main  # 安安心心拉取别人的最新代码
git checkout -b <新分支的名称> # 创建正确的专属分支
git stash pop         # 从口袋里把刚才的代码变回到当前工作区
```

**Q: 提交时发现我把包含密钥的 `.env` 文件给 add 进去了！**
**A: 千万别 commit！先把这个文件从“候车室”踢出去：**
```bash
git restore --staged .env
# 或者
git rm -r --cached .env
```

**Q: 我在这个分支上的活儿合入主干了，这分支还有用吗？**
**A: 没用了，建议砍掉，免得看花眼。**
```bash
git checkout main
git branch -D <你的分支名> # 删掉本地分支
```

---

## ⚠️ 针对我们 CA6123 项目的特别警告

为了防止发生世界末日级别的代码崩溃，我们约定：

1. **绝对不要碰别人的地盘！**
   - Hao: 负责 `orchestrator/*`
   - Member 2: 负责 `scout/*`
   - Member 3: 负责 `analyst/*` 和 `synthesizer/*`
   - Member 4: 负责 `critic/*`, `guardrails/*`

2. **`schemas.py` 是神圣不可侵犯的！**
   `src/agent_system/schemas.py` 定义了所有人要互相传输的数据结构。如果你因为功能的需要，非要在里面加一个新字段（哪怕只加一个 bool），**请务必先在微信群里跟大家说一声！！！** 上游乱改字段，下游同学的代码跑着跑着就会直接报错罢工。

3. **不要传 `.env` 或者 `data/`**
    你的 Gemini API key 如果传了进去有可能被坏人利用抓取大量账单！这在 `.gitignore` 里已经排除了，但切记不要手动强行添加它。
