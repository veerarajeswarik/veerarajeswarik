import os, json, urllib.request, datetime as dt, html, pathlib
UTC=dt.timezone.utc
now=dt.datetime.now(UTC); end=now.date(); start=end-dt.timedelta(days=364)
days=[start+dt.timedelta(days=i) for i in range(365)]
def request(url, query, variables, headers):
    req=urllib.request.Request(url, json.dumps({'query':query,'variables':variables}).encode(), {'Content-Type':'application/json','User-Agent':'crimson-profile-dashboard',**headers})
    with urllib.request.urlopen(req,timeout=40) as response: data=json.load(response)
    if data.get('errors'): raise RuntimeError('GraphQL request failed')
    return data['data']
def github():
    q='''query($u:String!,$f:DateTime!,$t:DateTime!){user(login:$u){contributionsCollection(from:$f,to:$t){contributionCalendar{weeks{contributionDays{date contributionCount}}} totalCommitContributions totalIssueContributions totalPullRequestContributions totalPullRequestReviewContributions}}}'''
    c=request('https://api.github.com/graphql',q,{'u':'veerarajeswarik','f':start.isoformat()+'T00:00:00Z','t':now.isoformat()},{'Authorization':'Bearer '+os.environ['GH_TOKEN']})['user']['contributionsCollection']
    return {dt.date.fromisoformat(d['date']):d['contributionCount'] for w in c['contributionCalendar']['weeks'] for d in w['contributionDays']},c
def leetcode():
    headers={'Referer':'https://leetcode.com/'}; url='https://leetcode.com/graphql'; u='VEERARAJESWARI'
    q='''query($u:String!,$y:Int!){matchedUser(username:$u){userCalendar(year:$y){submissionCalendar}}}'''
    counts={}
    for y in sorted({start.year,end.year}):
        raw=request(url,q,{'u':u,'y':y},headers)['matchedUser']['userCalendar']['submissionCalendar']
        for stamp,n in json.loads(raw).items():
            d=dt.datetime.fromtimestamp(int(stamp),UTC).date()
            if d.year==y: counts[d]=int(n)
    q='''query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}}'''
    stats=request(url,q,{'u':u},headers)['matchedUser']['submitStatsGlobal']['acSubmissionNum']
    return counts,next(x['count'] for x in stats if x['difficulty']=='All')
def svg(w,h,body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" rx="8" fill="#09090B"/>{body}</svg>'
def text(x,y,s,size=14,color='#a1a1aa'):
    return f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}">{html.escape(str(s))}</text>'
def render(gh,lc,stats,solved):
    a=[text(20,24,'Learning, building and solving problems — one day at a time.',15,'#f5f5f5')]; total=[]; last=None
    palette=['#21262d','#6e1027','#a70e30','#d90429','#ff526c']
    offset=(start.weekday()+1)%7
    for i,d in enumerate(days):
        g=gh.get(d,0); l=lc.get(d,0) if lc is not None else 0; n=g+l; total.append(n); col,row=divmod(i+offset,7); x=20+col*15; y=58+row*16
        if d.month!=last: a.append(text(x,49,d.strftime('%b'),10)); last=d.month
        level=0 if not g else 1 if g==1 else 2 if g<=3 else 3 if g<=6 else 4
        fill=palette[level] if g else '#4b351a' if l else palette[0]
        stroke='#f2b84b' if l else '#30363d'
        a.append(f'<rect x="{x}" y="{y}" width="13" height="13" rx="2" fill="{fill}" stroke="{stroke}" stroke-width="{1.3 if l else .5}"><title>{d}: GitHub {g}; LeetCode {l if lc is not None else "unavailable"}</title></rect>')
    a.append(text(20,191,f'{sum(total):,} recorded activities in the last 365 days'+(' (GitHub only)' if lc is None else ''),16,'#f5f5f5'))
    a.append(text(20,214,f'GitHub {sum(gh.get(d,0) for d in days):,} contributions',12,'#ff526c'))
    a.append(text(280,214,'LeetCode '+(f'{sum(lc.get(d,0) for d in days):,} submissions' if lc is not None else 'unavailable'),12,'#f2b84b'))
    a.append(text(20,235,'UTC · Gold outline = LeetCode activity · Submissions are not unique solves',10))
    streak=best=0
    for n in total: streak=streak+1 if n else 0; best=max(best,streak)
    current=0
    for n in reversed(total if total[-1] else total[:-1]):
        if not n: break
        current+=1
    b=[text(20,25,'Coding statistics',17,'#f5f5f5')]
    cards=[('Commits',stats['totalCommitContributions']),('Pull requests',stats['totalPullRequestContributions']),('Issues',stats['totalIssueContributions']),('PR reviews',stats['totalPullRequestReviewContributions']),('LeetCode solved (all time)',solved if solved is not None else 'Unavailable'),('Streak / best (days)',f'{current} / {best}' if lc is not None else 'Unavailable')]
    for i,(label,val) in enumerate(cards):
        x=20+i%3*270; y=42+i//3*62
        b.append(f'<rect x="{x}" y="{y}" width="250" height="54" rx="5" fill="#161b22" stroke="#30363d"/>'); b.extend([text(x+10,y+18,label,12),text(x+10,y+40,val,18,'#ff526c')])
    b.append(text(20,180,'GitHub and streak: rolling 365 days · Updated '+now.strftime('%Y-%m-%d %H:%M UTC'),10))
    a.append(text(20,257, f"LeetCode solved: {solved if solved is not None else 'Unavailable'}  ·  Best active streak: {best if lc is not None else 'Unavailable'} days",13,'#f5f5f5'))
    return svg(830,275,''.join(a)),svg(830,195,''.join(b))
def languages():
    totals={}; cursor=None
    q="""query($u:String!,$c:String){user(login:$u){repositories(first:50,after:$c,ownerAffiliations:OWNER,isFork:false,privacy:PUBLIC){pageInfo{hasNextPage endCursor}nodes{languages(first:100){edges{size node{name}}}}}}}"""
    while True:
        r=request('https://api.github.com/graphql',q,{'u':'veerarajeswarik','c':cursor},{'Authorization':'Bearer '+os.environ['GH_TOKEN']})['user']['repositories']
        for repo in r['nodes']:
            for e in repo['languages']['edges']:
                n=e['node']['name']; totals[n]=totals.get(n,0)+e['size']
        if not r['pageInfo']['hasNextPage']: break
        cursor=r['pageInfo']['endCursor']
    return totals
def render_languages(totals):
    a=[text(20,26,'Repository languages',17,'#f5f5f5'),text(20,46,'Public owned non-fork repositories · code bytes, not proficiency',11)]
    if not totals: return svg(830,85,''.join(a)+text(20,70,'No language data available'))
    pairs=sorted(totals.items(),key=lambda x:-x[1]); total=sum(totals.values()); top=pairs[:6]; rest=sum(v for _,v in pairs[6:]); top+= [('Other',rest)] if rest else []
    colors=['#ff334f','#b51638','#f2b84b','#4493f8','#a78bfa','#2ea043','#71717a']; x=20
    for i,(n,v) in enumerate(top):
        w=790*v/total; a.append(f'<rect x="{x}" y="60" width="{w}" height="12" fill="{colors[i]}"/>'); x+=w
        xx=20+i%3*270; yy=95+i//3*22; a.append(f'<circle cx="{xx+5}" cy="{yy-4}" r="4" fill="{colors[i]}"/>'); a.append(text(xx+15,yy,f'{n} {100*v/total:.1f}%',12))
    return svg(830,155,''.join(a))
if __name__=='__main__':
    gh,stats=github()
    try: lc,solved=leetcode()
    except Exception: print('LeetCode unavailable'); lc=solved=None
    try: lang=languages()
    except Exception: print('Language data unavailable'); lang={}
    path=pathlib.Path('assets'); path.mkdir(exist_ok=True)
    activity,statistics=render(gh,lc,stats,solved)
    for name,content in [('activity.svg',activity),('stats.svg',statistics),('languages.svg',render_languages(lang))]: (path/name).write_text(content,encoding='utf-8')
