python
import os
import re
import datetime
import urllib.request
import json

# Настройки берутся из секретов GitHub (безопасно)
VK_TOKEN = os.environ.get("VK_TOKEN")
VK_DOMAIN = os.environ.get("VK_DOMAIN")  # Короткое имя группы, например: durov или club12345
POSTS_COUNT = 50  # Сколько последних постов проверять за один запуск

os.makedirs("content/posts", exist_ok=True)

def get_vk_posts():
    # Если передан числовой ID со знаком минус, используем owner_id, иначе domain
    param = f"owner_id={VK_DOMAIN}" if VK_DOMAIN.startswith("-") else f"domain={VK_DOMAIN}"
    url = f"https://vk.com?{param}&count={POSTS_COUNT}&access_token={VK_TOKEN}&v=5.199"
    
    req = urllib.request.urlopen(url)
    data = json.loads(req.read().decode("utf-8"))
    
    if "error" in data:
        print("Ошибка VK API:", data["error"]["error_msg"])
        return []
    return data["response"]["items"]

def clean_filename(text):
    return re.sub(r'[^a-zA-Zа-яА-Я0-9_-]', '', text)[:40]

def save_posts(posts):
    for post in posts:
        # Пропускаем рекламные посты
        if post.get("marked_as_ads") == 1:
            continue
            
        post_id = post["id"]
        text = post.get("text", "").strip()
        if not text:
            continue

        # Дата публикации
        dt = datetime.datetime.fromtimestamp(post["date"], tz=datetime.timezone(datetime.timedelta(hours=3)))
        date_str = dt.strftime("%Y-%m-%dT%H:%M:%S+03:00")

        # Извлекаем хештеги для рубрикатора
        tags = re.findall(r'#([a-zA-Zа-яА-Я0-9_]+)', text)
        tags_str = json.dumps(tags, ensure_ascii=False)

        # Первая строка — заголовок, остальное — текст
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        title = lines[0][:100].replace('"', "'")
        body = "\n\n".join(lines[1:]) if len(lines) > 1 else lines[0]

        # Собираем картинки в максимальном качестве
        images_md = ""
        for att in post.get("attachments", []):
            if att["type"] == "photo":
                sizes = att["photo"]["sizes"]
                best_photo = max(sizes, key=lambda s: s["width"] * s["height"])
                images_md += f"\n\n![Иллюстрация]({best_photo['url']})"

        # Статистика для аналитики
        views = post.get("views", {}).get("count", 0)
        likes = post.get("likes", {}).get("count", 0)

        filename = f"content/posts/post-{post_id}.md"
        md_content = f"""---
title: "{title}"
date: {date_str}
tags: {tags_str}
views: {views}
likes: {likes}
---

{body}
{images_md}
"""
        with open(filename, "w", encoding="utf-8") as f:
            f.write(md_content)

if __name__ == "__main__":
    posts = get_vk_posts()
    save_posts(posts)
    print(f"Обработано постов: {len(posts)}")
