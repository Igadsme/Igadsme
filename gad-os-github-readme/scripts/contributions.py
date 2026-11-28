"""Render real GitHub contribution counts as an isometric SVG; no external dependencies."""
import os,json,urllib.request,datetime, pathlib, html
root=pathlib.Path(__file__).resolve().parents[1]
query='''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}'''
req=urllib.request.Request('https://api.github.com/graphql',data=json.dumps({'query':query,'variables':{'login':os.getenv('PROFILE_LOGIN','Igadsme')}}).encode(),headers={'Authorization':'Bearer '+os.environ['GH_TOKEN'],'Content-Type':'application/json','User-Agent':'gad-os-profile'})
with urllib.request.urlopen(req,timeout=30) as response: payload=json.load(response)
if payload.get('errors'): raise RuntimeError(str(payload['errors']))
cal=payload['data']['user']['contributionsCollection']['contributionCalendar']; weeks=cal['weeks']; total=cal['totalContributions']; peak=max(1,max(d['contributionCount'] for w in weeks for d in w['contributionDays']))
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="310" viewBox="0 0 1000 310" role="img">','<title>GitHub contributions over the past year</title>','<rect width="1000" height="310" rx="18" fill="#0c131d"/>','<path d="M25 230 L885 230 L970 170 L110 170 Z" fill="#1c2a39" stroke="#3b5265"/>',f'<text x="32" y="48" fill="#64e7e4" font-family="monospace" font-size="26" font-weight="bold">{total:,} CONTRIBUTIONS</text>','<text x="32" y="72" fill="#a8bbcd" font-family="monospace" font-size="14">PAST 12 MONTHS / LIVE GITHUB DATA</text>']
# Draw farthest rows first. Every cube corresponds to one contribution day.
for row in reversed(range(7)):
 for col,w in enumerate(weeks):
  for day in w['contributionDays']:
   if day['weekday']!=row: continue
   count=day['contributionCount']; x=35+col*15+(6-row)*11; y=229-(6-row)*9; h=3+int(104*(count/peak)**0.65); top=y-h; hue=174+int(102*col/max(1,len(weeks)-1)); sat=70 if count else 19; light=55 if count else 23
   svg.append(f'<g><title>{html.escape(day["date"])}: {count} contributions</title><path d="M{x} {top} l12 0 0 {h} -12 0 Z" fill="hsl({hue},{sat}%,{light-17}%)"/><path d="M{x+12} {top} l8 -6 0 {h} -8 6 Z" fill="hsl({hue},{sat}%,{light-9}%)"/><path d="M{x} {top} l8 -6 12 0 -8 6 Z" fill="hsl({hue},{sat}%,{light}%)"/></g>')
last=None
for col,w in enumerate(weeks):
 d=datetime.date.fromisoformat(w['contributionDays'][0]['date'])
 if d.month!=last:
  svg.append(f'<text x="{35+col*15}" y="263" fill="#b8c8da" font-family="monospace" font-size="11">{d.strftime("%b")}</text>'); last=d.month
svg.append('</svg>'); (root/'assets/contributions.svg').write_text('\n'.join(svg))
