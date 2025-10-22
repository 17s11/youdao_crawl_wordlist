# 有道单词本爬虫工具

本工具用于自动化抓取有道词典网页版单词本内容，支持邮箱/手机登录方式，可导出为CSV或PDF格式。

## 环境依赖

```bash
# 安装Python依赖（推荐Python 3.8+）
pip install playwright async-tqdm reportlab

# 安装Playwright浏览器（必须执行）
playwright install chromium
```

> **注意**：Windows系统需确保已安装[Microsoft Visual C++ Redistributable](https://aka.ms/vs/16/release/vc_redist_x64.exe)

## 配置说明

### 1. 修改`config.json`

```json
{
  "__comment_1__": "【必选】登录方式：",
  "__comment_2__": "  - 邮箱登录填 \"email\"，手机登录填 \"phone\"",
  "login_method": "phone",

  "__comment_4__": "【账号信息】",
  "credentials": {
    "email": "your_email@example.com",
    "password": "your_password",
    "phone": "12345678901"
  },

  "__comment_7__": "【输出格式】",
  "output_format": "pdf"
}
```

- **必填项**：
  - `login_method`：必须为`email`或`phone`
  - `credentials`：根据登录方式填写对应字段
    - 邮箱登录：需填写`email`和`password`
    - 手机登录：需填写11位`phone`号码
  - `output_format`：可选`csv`/`pdf`/留空（同时生成两种格式）

> **重要提示**：JSON文件不支持注释，`__comment_*__`字段仅作说明用，可安全删除

## 运行流程

1. 安装所有[环境依赖](#环境依赖)
2. 配置`config.json`文件
3. 执行主程序：
   ```bash
   python youdao_crawler.py
   ```
4. **手机登录时**：
   - 程序会自动打开浏览器并跳转到登录页
   - 点击获取验证码后，需在`100秒`内输入手机收到的验证码
   - 输入超时将自动退出

## 输出说明

| 格式 | 输出路径 | 文件名格式 |
|------|----------|------------|
| CSV | `./csv_output/` | `words_list_年-月-日_时-分.csv` |
| PDF | `./pdf_output/` | `words_list_年-月-日_时-分.pdf` |

- **CSV文件特性**：
  - 使用UTF-8 with BOM编码（Excel可直接打开）
- **PDF文件特性**：
  - A4横向排版
  - 页脚包含作者信息和GitHub链接
  - 使用微软雅黑字体（Windows系统）

## 重要规范

1. **爬虫行为**：
   - 所有等待时间使用`random.uniform()`随机生成（模拟人类操作）
   - 禁止修改为固定延迟

2. **常见问题**：
   - **登录失败**：检查手机号/邮箱格式、网络连接、验证码时效
   - **中文乱码**：确保系统已安装微软雅黑字体（Windows）
   - **浏览器报错**：执行`playwright install`重新安装浏览器

> 项目不会定期维护，更新全凭心情，应该不太可能（笑），最新版本请查看 [GitHub仓库](https://github.com/17s11)