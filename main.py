import aiohttp
import asyncio
import requests
import json
import os
import re

#Класс отвечающий за сетевые действия
class WBClient:
    def __init__(self):
        self.headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 YaBrowser/25.8.0.0 Safari/537.36',
    }

    #Функция для получения списка id товаров по запросу
    def get_products_list(self, query) -> list:
        url = f'https://u-search.wb.ru/exactmatch/ru/common/v18/search?ab_testing=false&appType=1&curr=rub&dest=-1255987&hide_dtype=11&inheritFilters=false&lang=ru&page=1&query={query}&resultset=catalog&sort=popular&spp=30&suppressSpellcheck=false'
        response = requests.get(url,headers=self.headers)
        response.raise_for_status()

        products = response.json().get('products', [])
        return products

    #Функция для получения информации о товаре
    def find_wb_url(self,product_id, max_basket=30) -> str:
        str_id = str(product_id)

        if len(str_id) == 7:
            vol, part = str_id[:2], str_id[:4]
        elif len(str_id) == 8:
            vol, part = str_id[:3], str_id[:5]
        else:
            vol, part = str_id[:4], str_id[:6]

        for basket_num in range(max_basket):
            url = f"https://basket-{str(basket_num).zfill(2)}.wbbasket.ru/vol{vol}/part{part}/{product_id}/info/ru/card.json"

            try:
                response = requests.get(url)
                if response.status_code == 200:
                    return url
            except:
                continue

class WBParser:
    def __init__(self, client: WBClient):
        self.client = client


    @staticmethod
    #находит значение ключа в json карточке
    def get_value(grouped_options, option_name) -> str:
        for group in grouped_options:
            for option in group.get('options', []):
                if option.get('name') == option_name:
                    return option.get('value')

        return 'Не найдено'

    def parse_product_info(self, query) -> list:
        #беру список id и данные о отзывах
        products = self.client.get_products_list(query)
        rate_data = [{
        'id' : product.get('id', []),
        'feedbacks' : product.get('feedbacks', 0),
        'total_rating' : product.get('reviewRating', 0)
        }
        for product in products   ]
        all_data = []

        for id in rate_data:
            #Забираю ответ от сайта, формирую его в json, беру нужные данные
            response = requests.get(self.client.find_wb_url(id.get('id')), headers=self.client.headers)
            data = response.json()
            stuff = self.get_value(data.get('grouped_options', []), 'Состав')


            product_info = {
                'name': data['imt_name'],
                'id': data['nm_id'],
                'clothes': data['subj_name'],
                'color': self.get_value(data.get('grouped_options', []), 'Цвет'),
                'stuff': re.sub('[0-9%°;]', '', stuff).strip().split(' ')[0],
                'brand': data.get('selling', []).get('brand_name', [])
            }

            all_data.append(product_info)
            print(product_info)
        return all_data


class JSONStorage:
    def __init__(self, filename):
        self.filename = filename

    def save(self, data):
        if not os.path.exists(self.filename) or os.stat(self.filename).st_size == 0:
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump([data], f, ensure_ascii=False, indent=4)
        else:
            with open(self.filename, 'r+', encoding='utf-8') as f:
                json_data = json.load(f)
                json_data.append(data)
                f.seek(0)
                json.dump(json_data, f, ensure_ascii=False, indent=4)
                f.truncate()


client = WBClient()
parser = WBParser(client)
storage = JSONStorage('product_information.json')

query = input('Введите запрос: ')
data = parser.parse_product_info(query)
storage.save(data)
print(f'Завершено')

# pricedown - на понижение цены
# https://www.wildberries.ru/catalog/0/search.aspx?page=1&sort=pricedown&search=футболка&priceU=12500%3B52200 125-522arch.wb.ru/exactmatch/ru/common/v18/search?ab_testing=false&appType=1&curr=rub&dest=-1255987&hide_dtype=11&inheritFilters=false&lang=ru&page=1&query=футболка&resultset=catalog&sort=popular&spp=30&suppressSpellcheck=false'

