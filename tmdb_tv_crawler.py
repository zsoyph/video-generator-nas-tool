import urllib.request
import urllib.error
from bs4 import BeautifulSoup
import time
import csv
import re

# 设置请求头
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'zh-CN,zh;q=0.8,en-US;q=0.5,en;q=0.3',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# 电视剧数据列表
tv_shows = []

# 目标电视剧数量
target_count = 500

# 当前已获取的电视剧数量
current_count = 0

# 当前页码
page = 1

# 基础URL
base_url = 'https://www.themoviedb.org/tv/top-rated'

def get_tv_shows_from_page(url):
    """
    从指定页面获取电视剧数据
    """
    try:
        # 创建请求对象
        req = urllib.request.Request(url, headers=headers)
        
        # 发送请求
        print(f'正在请求页面: {url}')
        with urllib.request.urlopen(req, timeout=30) as response:
            # 读取响应内容
            content = response.read().decode('utf-8')
        
        print(f'页面获取成功，长度: {len(content)} 字符')
        
        # 解析HTML
        soup = BeautifulSoup(content, 'html.parser')
        
        # 查找电视剧列表
        tv_containers = soup.find_all('div', class_='card')
        print(f'找到 {len(tv_containers)} 个卡片元素')
        
        # 过滤出真正的电视剧卡片
        tv_cards = []
        for card in tv_containers:
            card_classes = card.get('class', [])
            if 'filter_panel' not in card_classes:
                tv_cards.append(card)
        
        print(f'过滤后得到 {len(tv_cards)} 个电视剧卡片')
        
        # 提取电视剧信息
        page_tv_shows = []
        for i, card in enumerate(tv_cards):
            try:
                # 提取电视剧标题
                title_elem = card.find('h2')
                if title_elem and title_elem.a:
                    title = title_elem.a.get_text(strip=True)
                else:
                    title = '未知'
                
                # 提取评分
                rating_elem = card.find('div', class_='user_score_chart')
                if rating_elem:
                    percent = rating_elem.get('data-percent')
                    if percent:
                        rating = f"{int(percent)/10:.1f}"
                    else:
                        rating = '0.0'
                else:
                    rating = '0.0'
                
                # 提取上映日期
                date_elem = card.find('p')
                if date_elem:
                    date_text = date_elem.get_text(strip=True)
                    # 提取年份
                    year_match = re.search(r'\d{4}', date_text)
                    if year_match:
                        year = year_match.group(0)
                    else:
                        year = '未知'
                else:
                    year = '未知'
                
                # 提取电视剧详情页链接
                detail_link_elem = card.find('a', class_='image')
                if detail_link_elem:
                    detail_link = detail_link_elem.get('href')
                    full_detail_link = f"https://www.themoviedb.org{detail_link}"
                else:
                    full_detail_link = ''
                
                # 暂时使用英文标题，后续会尝试获取中文标题
                chinese_title = title
                
                # 初始化电视剧特有信息
                seasons = '未知'
                episodes = '未知'
                
                tv_data = {
                    'title': chinese_title,
                    'rating': rating,
                    'year': year,
                    'seasons': seasons,
                    'episodes': episodes,
                    'detail_link': full_detail_link
                }
                
                page_tv_shows.append(tv_data)
                print(f'  电视剧 {i+1}: {title} ({year}) - {rating}')
                
            except Exception as e:
                print(f'  提取电视剧信息时出错: {e}')
                continue
        
        return page_tv_shows
        
    except urllib.error.URLError as e:
        print(f'URL错误: {e}')
        return []
    except urllib.error.HTTPError as e:
        print(f'HTTP错误: {e.code} - {e.reason}')
        return []
    except Exception as e:
        print(f'获取页面时出错: {e}')
        import traceback
        traceback.print_exc()
        return []

def get_chinese_title_and_details(detail_link):
    """
    尝试从详情页获取中文标题和电视剧特有信息
    """
    try:
        # 创建请求对象
        req = urllib.request.Request(detail_link, headers=headers)
        
        # 发送请求
        with urllib.request.urlopen(req, timeout=20) as response:
            # 读取响应内容
            content = response.read().decode('utf-8')
        
        # 解析HTML
        soup = BeautifulSoup(content, 'html.parser')
        
        # 查找中文标题
        chinese_title = ''
        
        # 检查标题区域
        title_area = soup.find('div', class_='title')
        if title_area:
            # 查找可能的中文标题元素
            alt_titles = title_area.find_all('h1')
            for h1 in alt_titles:
                # 检查是否包含中文字符
                if re.search(r'[\u4e00-\u9fa5]', h1.get_text()):
                    chinese_title = h1.get_text(strip=True)
                    break
        
        # 如果没有找到，尝试其他位置
        if not chinese_title:
            # 检查原始标题区域
            original_title = soup.find('div', class_='original_title')
            if original_title:
                # 检查相邻元素是否有中文标题
                siblings = original_title.find_next_siblings()
                for sibling in siblings:
                    if re.search(r'[\u4e00-\u9fa5]', sibling.get_text()):
                        chinese_title = sibling.get_text(strip=True)
                        break
        
        # 提取电视剧特有信息
        seasons = '未知'
        episodes = '未知'
        
        # 查找剧集信息区域
        info_section = soup.find('section', class_='facts')
        if info_section:
            # 查找包含季数和集数的元素
            facts = info_section.find_all('p')
            for fact in facts:
                fact_text = fact.get_text(strip=True)
                # 提取季数
                if 'Season' in fact_text or '季' in fact_text:
                    season_match = re.search(r'\d+', fact_text)
                    if season_match:
                        seasons = season_match.group(0)
                # 提取集数
                if 'Episode' in fact_text or '集' in fact_text:
                    episode_match = re.search(r'\d+', fact_text)
                    if episode_match:
                        episodes = episode_match.group(0)
        
        return chinese_title, seasons, episodes
        
    except Exception as e:
        print(f'获取详情页信息错误: {e}')
        return '', '未知', '未知'

def main():
    """
    主函数，执行爬取任务
    """
    global current_count, page
    
    print(f'开始爬取TMDB前{target_count}部最高评分电视剧...')
    
    try:
        while current_count < target_count:
            # 构建当前页URL
            if page == 1:
                current_url = base_url
            else:
                current_url = f"{base_url}?page={page}"
            
            print(f'\n=== 第{page}页 ===')
            
            # 获取当前页电视剧数据
            page_tv_shows = get_tv_shows_from_page(current_url)
            
            if not page_tv_shows:
                print(f'第{page}页获取失败，尝试下一页...')
                page += 1
                time.sleep(5)  # 增加延迟
                continue
            
            # 处理每部电视剧
            for tv_show in page_tv_shows:
                if current_count >= target_count:
                    break
                
                # 尝试获取中文标题和详细信息
                if tv_show['detail_link']:
                    chinese_title, seasons, episodes = get_chinese_title_and_details(tv_show['detail_link'])
                    if chinese_title:
                        tv_show['title'] = chinese_title
                    if seasons != '未知':
                        tv_show['seasons'] = seasons
                    if episodes != '未知':
                        tv_show['episodes'] = episodes
                    
                    # 增加延迟，避免请求过快
                    time.sleep(1)
                
                # 添加到结果列表
                tv_shows.append(tv_show)
                current_count += 1
                
                if current_count % 10 == 0:
                    print(f'\n已获取 {current_count}/{target_count} 部电视剧')
            
            # 增加延迟，避免请求过快
            print(f'第{page}页处理完成，等待3秒...')
            time.sleep(3)
            page += 1
            
            # 限制最大页数，避免无限循环
            if page > 30:
                print('已达到最大页数限制')
                break
        
        print(f'\n=== 爬取完成 ===')
        print(f'共获取 {len(tv_shows)} 部电视剧')
        
        # 生成CSV文件
        output_file = 'tmdb_top_tv_shows.csv'
        save_tv_data(tv_shows, output_file)
        
        print(f'数据已保存到 {output_file}')
        print(f'文件包含 {len(tv_shows)} 条记录')

def save_tv_data(data, file_path):
    """
    保存电视剧数据到CSV文件
    """
    with open(file_path, 'w', newline='', encoding='utf-8-sig') as csvfile:
        fieldnames = ['电视剧名称（中文）', '评分', '发行年份', '季数', '集数']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # 写入表头
        writer.writeheader()
        
        # 写入数据
        for tv_show in data:
            writer.writerow({
                '电视剧名称（中文）': tv_show['title'],
                '评分': tv_show['rating'],
                '发行年份': tv_show['year'],
                '季数': tv_show['seasons'],
                '集数': tv_show['episodes']
            })

def main():
    """
    主函数，执行爬取任务
    """
    global current_count, page
    
    print(f'开始爬取TMDB前{target_count}部最高评分电视剧...')
    
    try:
        while current_count < target_count:
            # 构建当前页URL
            if page == 1:
                current_url = base_url
            else:
                current_url = f"{base_url}?page={page}"
            
            print(f'\n=== 第{page}页 ===')
            
            # 获取当前页电视剧数据
            page_tv_shows = get_tv_shows_from_page(current_url)
            
            if not page_tv_shows:
                print(f'第{page}页获取失败，尝试下一页...')
                page += 1
                time.sleep(5)  # 增加延迟
                continue
            
            # 处理每部电视剧
            for tv_show in page_tv_shows:
                if current_count >= target_count:
                    break
                
                # 尝试获取中文标题和详细信息
                if tv_show['detail_link']:
                    chinese_title, seasons, episodes = get_chinese_title_and_details(tv_show['detail_link'])
                    if chinese_title:
                        tv_show['title'] = chinese_title
                    if seasons != '未知':
                        tv_show['seasons'] = seasons
                    if episodes != '未知':
                        tv_show['episodes'] = episodes
                    
                    # 增加延迟，避免请求过快
                    time.sleep(1)
                
                # 添加到结果列表
                tv_shows.append(tv_show)
                current_count += 1
                
                if current_count % 10 == 0:
                    print(f'\n已获取 {current_count}/{target_count} 部电视剧')
                    # 每获取100条数据保存一次
                    if current_count % 100 == 0:
                        temp_file = f'tmdb_top_tv_shows_temp_{current_count}.csv'
                        save_tv_data(tv_shows, temp_file)
                        print(f'临时保存数据到 {temp_file}')
            
            # 增加延迟，避免请求过快
            print(f'第{page}页处理完成，等待3秒...')
            time.sleep(3)
            page += 1
            
            # 限制最大页数，避免无限循环
            if page > 30:
                print('已达到最大页数限制')
                break
        
        print(f'\n=== 爬取完成 ===')
        print(f'共获取 {len(tv_shows)} 部电视剧')
        
        # 生成CSV文件
        output_file = 'tmdb_top_tv_shows.csv'
        save_tv_data(tv_shows, output_file)
        
        print(f'数据已保存到 {output_file}')
        print(f'文件包含 {len(tv_shows)} 条记录')
        
    except Exception as e:
        print(f'主程序出错: {e}')
        import traceback
        traceback.print_exc()
        # 出错时保存已获取的数据
        if tv_shows:
            error_file = 'tmdb_top_tv_shows_error.csv'
            save_tv_data(tv_shows, error_file)
            print(f'出错时保存数据到 {error_file}')
        traceback.print_exc()

if __name__ == '__main__':
    main()
