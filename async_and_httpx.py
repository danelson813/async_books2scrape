import httpx
import asyncio
import csv
from bs4 import BeautifulSoup
from tqdm.asyncio import tqdm

urls = [f"https://books.toscrape.com/catalogue/page-{i}.html" for i in range(1, 51)]


async def fetch_all(urls_):
    async with httpx.AsyncClient() as client:
        tasks = [safe_fetch(client, url) for url in tqdm(urls_)]
        results = await asyncio.gather(*tasks)
        return results


semaphore = asyncio.Semaphore(10)


async def safe_fetch(client, url):
    async with semaphore:
        return await fetch_with_retries(client, url)


async def fetch_with_retries(client, url, retries=3):
    for attempt in range(retries):
        try:
            response = await client.get(url, timeout=10)
            if response.status_code == 200:
                return response.text
        except httpx.RequestError:
            await asyncio.sleep(1)
    return None


def extract_data(html, results=None):
    if results is None:
        results = []
    soup = BeautifulSoup(html, "html.parser")
    books = soup.find_all("article", {"class": "product_pod"})
    for book in books:
        result = {
            "title": book.find("a").find("img")["alt"],
            "price": book.find("p", {"class": "price_color"}).text[1:],
        }
        results.append(result)

    return results


responses = asyncio.run(fetch_all(urls))
final = []
data = [extract_data(html) for html in responses if html]
for item in data:
    final.extend(item)
keys = final[0].keys()
with open("scraped_titles&prices.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=keys)
    writer.writeheader()
    writer.writerows(final)
