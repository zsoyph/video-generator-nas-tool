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
    'Accept-Encoding': 'gzip, deflate, br',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1'
}

# 电影数据列表
movies = []

# 目标电影数量
target_count = 500

# 当前已获取的电影数量
current_count = 0

# 当前页码
page = 1

# 基础URL
base_url = 'https://www.themoviedb.org/movie/top-rated'

def get_movies_from_page(url):
    """
    从指定页面获取电影数据
    """
    try:
        # 创建请求对象
        req = urllib.request.Request(url, headers=headers)
        
        # 发送请求
        with urllib.request.urlopen(req, timeout=30) as response:
            # 读取响应内容
            content = response.read().decode('utf-8')
        
        # 解析HTML
        soup = BeautifulSoup(content, 'html.parser')
        
        # 查找电影列表
        movie_containers = soup.find_all('div', class_='card')
        
        # 过滤出真正的电影卡片
        movie_cards = []
        for card in movie_containers:
            if 'filter_panel' not in card.get('class', []):
                movie_cards.append(card)
        
        # 提取电影信息
        page_movies = []
        for card in movie_cards:
            # 提取电影标题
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
            
            # 提取电影详情页链接
            detail_link_elem = card.find('a', class_='image')
            if detail_link_elem:
                detail_link = detail_link_elem.get('href')
                full_detail_link = f"https://www.themoviedb.org{detail_link}"
            else:
                full_detail_link = ''
            
            # 暂时使用英文标题，后续会尝试获取中文标题
            chinese_title = title
            
            page_movies.append({
                'title': chinese_title,
                'rating': rating,
                'year': year,
                'detail_link': full_detail_link
            })
        
        return page_movies
        
    except urllib.error.URLError as e:
        print(f'URL错误: {e}')
        return []
    except Exception as e:
        print(f'其他错误: {e}')
        return []

def get_chinese_title(detail_link):
    """
    尝试从详情页获取中文标题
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
        # 尝试不同的可能位置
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
        
        return chinese_title
        
    except Exception as e:
        print(f'获取中文标题错误: {e}')
        return ''

def main():
    """
    主函数，执行爬取任务
    """
    global current_count, page
    
    print(f'开始爬取TMDB前{target_count}部最高评分电影...')
    
    while current_count < target_count:
        # 构建当前页URL
        if page == 1:
            current_url = base_url
        else:
            current_url = f"{base_url}?page={page}"
        
        print(f'正在爬取第{page}页: {current_url}')
        
        # 获取当前页电影数据
        page_movies = get_movies_from_page(current_url)
        
        if not page_movies:
            print(f'第{page}页获取失败，尝试下一页...')
            page += 1
            time.sleep(2)  # 增加延迟
            continue
        
        print(f'第{page}页找到 {len(page_movies)} 部电影')
        
        # 处理每部电影
        for movie in page_movies:
            if current_count >= target_count:
                break
            
            # 尝试获取中文标题
            if movie['detail_link']:
                chinese_title = get_chinese_title(movie['detail_link'])
                if chinese_title:
                    movie['title'] = chinese_title
                
                # 增加延迟，避免请求过快
                time.sleep(1)
            
            # 添加到结果列表
            movies.append(movie)
            current_count += 1
            
            print(f'已获取 {current_count}/{target_count}: {movie["title"]} ({movie["year"]}) - {movie["rating"]}')
        
        # 增加延迟，避免请求过快
        time.sleep(3)
        page += 1
    
    print(f'爬取完成，共获取 {len(movies)} 部电影')
    
    # 生成CSV文件
    output_file = 'tmdb_top_500_movies.csv'
    with open(output_file, 'w', newline='', encoding='utf-8-sig') as csvfile:
        fieldnames = ['影片名称（中文）', '评分', '发行年份']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        # 写入表头
        writer.writeheader()
        
        # 写入数据
        for movie in movies:
            writer.writerow({
                '影片名称（中文）': movie['title'],
                '评分': movie['rating'],
                '发行年份': movie['year']
            })
    
    print(f'数据已保存到 {output_file}')

if __name__ == '__main__':
    main()
