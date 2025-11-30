from output_moudle import convert_to_csv, generate_vocabulary_pdf

from playwright.async_api import async_playwright, TimeoutError
import random
import sys
import os
import json
import asyncio
import tqdm


async def input_with_timeout(prompt, timeout):
    """等待用户输入验证码，带超时"""
    print(prompt, end='', flush=True)
    loop = asyncio.get_event_loop()
    try:
        return await asyncio.wait_for(loop.run_in_executor(None, sys.stdin.readline), timeout)
    except asyncio.TimeoutError:
        return None

async def enter_wordlist_emaillway(p,config):
    """
    使用邮箱和密码登录有道词典网页版单词本。
    尝试从本地存储的 cookies 恢复登录状态，如果失败则执行邮箱密码登录流程。
    登录成功后保存 cookies。
    """
    personal_email = config["credentials"]['email']
    personal_password = config["credentials"]['password']
    if len(personal_email)==0 and len(personal_password)==0:
        print("❌ 请在config.json中填写邮箱和密码。")
        return None, None
    else:
        print(f'确认邮箱地址和密码无误\n {personal_email} , 密码:{personal_password}')
        await asyncio.sleep(3)


    print("🚀🚀🚀 启动浏览器") # headless=False 时不是无头浏览器，只是显示出来

    # 使用 launch_persistent_context 替代 launch 来实现更好的数据持久化
    user_data_dir = './youdao_data_email'
    context = await p.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        headless=False,
        # channel='chrome'
    )
    
    page = await context.new_page()
    print('🌐 开始邮箱登录流程')

    target_url = "https://www.youdao.com/webwordbook/wordlist"
    await page.goto(target_url)
    # 等待页面加载，但不设置过长，因为可能需要登录
    await page.wait_for_load_state('networkidle', timeout=10000)
    await asyncio.sleep(random.uniform(2, 3.5)) # 额外等待确保页面完全加载
    login_button_word = "text=登录"
    detect_url = page.url

    if detect_url != target_url:
        print("🔐 检测到未登录状态，尝试查找登录按钮...")
        try:
            # 等待登录按钮出现
            await page.wait_for_selector(login_button_word, state="visible", timeout=5000)
            print("🌐 登录按钮已找到，点击进入登录界面")
            await page.click(login_button_word)

            # 等待登录框的 iframe 加载
            iframe_handle = await page.wait_for_selector(
                'iframe[src*="passport.youdao.com"]', timeout=10000
            )
            iframe = await iframe_handle.content_frame()

            # 点击邮箱登录选项卡
            email_login_button_selector = '#mailModule'
            await iframe.wait_for_selector(email_login_button_selector, state="visible", timeout=15000)
            await iframe.click(email_login_button_selector)
            print("📧 已切换到邮箱登录模式。")

            # 输入邮箱
            email_input_selector = 'input[name="email"]'
            await iframe.wait_for_selector(email_input_selector, state="visible", timeout=15000)
            await iframe.fill(email_input_selector, personal_email)
            print(f"📧 已输入邮箱: {personal_email}")

            # 输入密码
            password_input_selector = 'input[name="password"]'
            await iframe.wait_for_selector(password_input_selector, state="visible", timeout=15000)
            await iframe.fill(password_input_selector, personal_password)
            print("🔒 已输入密码。")

            # 点击登录按钮
            button_login_selector = '#dologin'
            await asyncio.sleep(random.uniform(1.5, 2.5)) # 短暂等待确保输入稳定
            await iframe.wait_for_selector(button_login_selector, state="visible", timeout=15000)
            await iframe.click(button_login_selector)
            print("👤 正在提交登录信息...")

            # 等待登录完成，检查页面跳转或加载状态
            await asyncio.sleep(random.uniform(7, 9)) # 给登录过程一些时间
            await page.wait_for_load_state('networkidle', timeout=15000) # 等待网络空闲
            # 也可以尝试等待特定的已登录元素出现

            # 检查登录是否成功 (可以根据实际登录后页面的URL或元素判断)
            # 这里简单地检查是否回到了目标页面或有道首页（可能需要调整）
            current_url = page.url
            print(f"🔍 登录后当前页面URL: {current_url}")
            if current_url == target_url or current_url == "https://www.youdao.com/":
                print("✅ 邮箱密码登录成功！")
                # 重新加载页面以确保内容正确加载
                await page.reload()
                await asyncio.sleep(random.uniform(2, 4))
                await page.wait_for_load_state('networkidle', timeout=10000)
                if current_url == "https://www.youdao.com/":
                    await asyncio.sleep(random.uniform(2, 3))
                    await page.goto(target_url)
                    await page.wait_for_load_state('networkidle', timeout=10000)
            else:
                print(f"❌ 登录可能失败，当前URL: {current_url}")
                print("   请检查用户名、密码或网站登录流程是否有变。")
                # 可以选择在此处截图以便调试
                # await page.screenshot(path="login_failed.png")
                await asyncio.sleep(random.uniform(4, 6)) # 短暂等待查看状态

        except Exception as e:
            print(f"❌ 邮箱登录过程中出错: {type(e).__name__} - {e},请检查登录流程和config信息。")
            # 可以选择在此处截图以便调试
            # await page.screenshot(path="login_error.png")
            await asyncio.sleep(random.uniform(1, 3))
    else:
        print("✅ 已经是登录状态（或已处于目标页面），无需重新登录")
    return page, context # 返回 page 和 context 以便后续使用

async def enter_wordlist_phoneway(p, config):
    """
    通过手机号验证码方式登录有道词典网页版，并进入单词本页面。
    
    参数:
        p (Playwright): Playwright 实例对象，用于控制浏览器操作。
        config (dict): 配置信息字典（虽然当前函数中未使用该参数）。
        
    返回:
        tuple: 包含两个元素：
            - page (Page): 登录成功后的页面对象。
            - context (BrowserContext): 浏览器上下文对象，可用于后续操作。
    """

    personal_phone_number = config["credentials"]['phone']
    if len(personal_phone_number) != 11: # 检查手机号长度
        print("❌ 手机号长度有误，请检查config信息。")
        return None, None
    else:
        print(f"✅ 手机号长度正确，请确认手机号是否正确。\n 电话号码：{personal_phone_number}")
        await asyncio.sleep(3)

    print("🚀🚀🚀 启动浏览器") 

    # 使用持久化用户数据目录启动 Chromium 浏览器，便于保持登录状态等信息
    user_data_dir = './youdao_data_phone'
    context = await p.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        headless=False,
        #channel='chrome'
    )

    page = await context.new_page()
    print('🌐 开始手机验证码登录流程')
    target_url = "https://www.youdao.com/webwordbook/wordlist"
    await page.goto(target_url)
    await page.wait_for_load_state('networkidle', timeout=10000)

    login_button_word = "text=登录"
    detect_url = page.url

    # 判断是否需要进行登录流程
    if detect_url != target_url:
        try:
            # 检查是否存在登录按钮，若存在则表示未登录
            await page.wait_for_selector(login_button_word, 
                                        state="visible", timeout=1000)
            print("⚠️ 需要手机验证码登录！")
            await page.click(login_button_word)
            print("🌐登录按钮已点击,进入登陆界面,使用手机验证码登录")

            # 定位并切换到登录 iframe 页面
            iframe_handle =  await page.wait_for_selector( 'iframe[src*="passport.youdao.com"]',
                                                        timeout=5000  )
            iframe =  await iframe_handle.content_frame()

            # 定义选择器常量
            phone_fiil_selector = "#phoneipt"
            code_fill_selector = '[name="phonecode"]'
            login_button_selector = 'text="登 录"'
            wait_time = 100

            # 填写手机号码
            await iframe.wait_for_selector(phone_fiil_selector, state="visible", timeout=15000)
            await iframe.fill(phone_fiil_selector, personal_phone_number)

            await asyncio.sleep(random.uniform(2, 4))
            await iframe.click(".j-power-btn.tabfocus.getsmscode")   # 获取验证码
            print(f"⏰已点击获取验证码按钮,请尽快输入验证码,倒计时：{wait_time}")

            # 等待用户手动输入验证码
            try:
                phone_code = await input_with_timeout("⚠️ ⚠️ ⚠️请输入手机验证码⚠️ ⚠️ ⚠️ ：", wait_time)
            except asyncio.TimeoutError:
                print("⏰ 手机验证码输入超时，请重新运行，程序结束！")
                await context.close()
                return

            if phone_code is not None:
                # 输入验证码并提交登录表单
                await iframe.fill(code_fill_selector, phone_code)
                await asyncio.sleep(random.uniform(2, 4)) 

                await iframe.wait_for_selector(login_button_selector, state="visible", timeout=15000)
                await iframe.click(login_button_selector)
                await asyncio.sleep(random.uniform(10, 12))

                current_url = page.url
                # 校验是否登录成功
                if current_url == target_url or current_url == "https://www.youdao.com/":
                    print("✅ 登录成功！")
                    await page.wait_for_load_state('networkidle')
                    await asyncio.sleep(random.uniform(1, 2))
                    if current_url == "https://www.youdao.com/":
                        await asyncio.sleep(random.uniform(2, 3))
                        await page.goto(target_url)
                        await page.wait_for_load_state('networkidle', timeout=10000)
                else:
                    print("❌ 登录失败，请重新运行，程序结束！  80%因为验证码错误，这都能输错，你是小丑吗🤡？")
                    await asyncio.sleep(random.uniform(5, 6))
                    await context.close()
                    return

            else:
                print("❌ 手机验证码输入超时，请重新运行，程序结束！,请检察config.json文件")
                await context.close()
                return

        except TimeoutError:
            print("✅ 已经是登录状态，无需重新登录")

        except Exception as e:
            print(f"❌ 手机验证码登录时出错: {e},请检察config.json文件")
            await context.close()
            return
    
    else:
        print("✅ 已经是登录状态，无需重新登录")
    
    await asyncio.sleep(random.uniform(1, 2))
    return page, context
    


async def fetch_wordlist_raw(page):
    """
    异步函数：从网页中抓取单词列表并保存为 JSON 文件。

    参数:
        page (playwright.async_api.Page): 已经加载目标页面的 Playwright 页面对象。

    返回值:
        None: 无返回值，结果将写入本地文件 "words_crawler_list.json"。

    功能说明:
        1. 等待页面中的单词卡片和分页按钮加载完成；
        2. 获取总页数，并依次遍历每一页；
        3. 提取每个单词及其释义，构造字典列表；
        4. 模拟人类操作延迟，防止请求过快被封；
        5. 将最终结果保存到 JSON 文件中。
    """
    print("⏰开始抓取单词列表...")

    # 随机等待一段时间模拟用户行为
    await asyncio.sleep(random.uniform(1, 2))

    word_card_slelctor = ".word-cord"
    next_page_selector = ".pagination-button.next"

    try:
        # 等待单词卡片出现，并尝试获取总页数
        await page.wait_for_selector(word_card_slelctor, state="visible", timeout=3000)
        total_page = await page.get_by_text("共", exact=False).filter(has_text="页").text_content()
    except:
        print(f"❌ 词表没有找到单词！")
        return

    words_json = []

    try:
        # 解析总页数并开始循环抓取每一页的内容
        total_page = int(total_page[2:-2])
        print(f"total_page:{total_page},开始尝试爬取单词列表。")
        if total_page == 1:
            for i in range(page_count_count):
                word_name = await word_list.nth(i).locator('.word-name').text_content()
                word_mean = await word_list.nth(i).locator('.word-detail').text_content()
                words_json.append({
                    "word": word_name.strip(),
                    "definition": word_mean.strip()
                })
            await asyncio.sleep(random.uniform(1.2, 3.4))

        for i in tqdm.tqdm(range(total_page)):
            # 等待当前页的单词卡片加载完成
            await page.wait_for_selector(word_card_slelctor, state="visible", timeout=3000)
            word_list = page.locator(word_card_slelctor)
            page_count_count = await word_list.count()

            # 遍历当前页的所有单词项，提取名称和释义
            for j in range(page_count_count):
                word_name = await word_list.nth(j).locator('.word-name').text_content()
                word_mean = await word_list.nth(j).locator('.word-detail').text_content()
                words_json.append({
                    "word": word_name.strip(),
                    "definition": word_mean.strip()
                })
            if i < total_page - 1:
                # 点击下一页按钮并等待新页面加载
                await page.wait_for_selector(next_page_selector, state='visible', timeout=3000)
                await page.click(next_page_selector)

            # 随机休眠模拟人工翻页
            await asyncio.sleep(random.uniform(1.2, 3.4))

        print(f"✅ 单词列表获取成功！")

    except Exception as e:
        print(f"❌ 获取单词列表时出错: {e}")

    # 将收集到的单词数据写入 JSON 文件
    # with open("words_crawler_list.json", "w", encoding="utf-8") as f:
    #     json.dump(words_json, f, ensure_ascii=False, indent=2)

    return words_json



async def main():
    async with async_playwright() as p:
        with open("config.json", "r", encoding="utf-8") as f:
            config = json.load(f)
        if config['login_method'] == 'phone':
            page,contxt =  await enter_wordlist_phoneway(p,config)
        elif config['login_method'] == 'email':
            page,contxt =  await enter_wordlist_emaillway(p,config)
        else:
            print("❌ 请在config.json中填写正确的登录方式！")
        try:
            words_json = await fetch_wordlist_raw(page)
            if config['output_format'] == 'csv':
                convert_to_csv(words_json)
                print("✅ 单词列表已保存为 CSV 文件！请检查当前目录下的 csv_output文件夹。")
            elif config['output_format'] == 'pdf':
                generate_vocabulary_pdf(words_json)
                print("✅ 单词列表已保存为 PDF 文件！请检查当前目录下的 pdf_output文件夹。")
            else:
                convert_to_csv(words_json)
                generate_vocabulary_pdf(words_json)
                print("❗ 未指定输出格式！\n ✅ 单词列表已保存为 CSV 和 PDF 文件！请检查当前目录下的 csv_output和pdf_output文件夹。")
        except Exception as e:
            print(f"❌ 获取单词列表时出错: {e}")

if __name__ == "__main__":
    asyncio.run(main())
