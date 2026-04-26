import sys, io, json, urllib.request
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', errors='replace')
url = 'https://wttr.in/Hangzhou?format=j1&lang=zh'
req = urllib.request.Request(url, headers={'User-Agent': 'curl/7.0', 'Accept-Language': 'zh-CN'})
data = json.loads(urllib.request.urlopen(req, timeout=10).read())
c = data['current_condition'][0]
w = data['weather'][0]

temp = c['temp_C']
weather = c['lang_zh'][0]['value']
humidity = c['humidity']
mint = w['mintempC']
maxt = w['maxtempC']

print(f'temp:{temp}C')
print(f'weather:{weather}')
print(f'humidity:{humidity}%')
print(f'mintemp:{mint}C')
print(f'maxtemp:{maxt}C')
