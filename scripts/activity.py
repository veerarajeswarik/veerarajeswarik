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
def render(gh,lc,stats,solved):
    a=['<svg xmlns="http://www.w3.org/2000/svg" width="830" height="365" viewBox="0 0 830 365" role="img" aria-label="Engineering activity dashboard">','<rect width="830" height="365" rx="12" fill="#0d1117" stroke="#30363d"/>']
    def text(x,y,s,size=12,color='#a1a1aa',weight=400): a.append(f'<text x="{x}" y="{y}" font-family="Arial,sans-serif" font-size="{size}" fill="{color}" font-weight="{weight}">{html.escape(str(s))}</text>')
    text(24,32,'ENGINEERING ACTIVITY',19,'#f5f5f5',700); text(24,53,'GitHub + LeetCode | rolling 365 days | UTC')
    offset=(start.weekday()+1)%7; palette=['#21262d','#450d1b','#80132a','#ba1536','#ff334f']; total=[]; lastmonth=None
    for i,d in enumerate(days):
        g=gh.get(d,0); l=lc.get(d,0) if lc is not None else 0; n=g+l; total.append(n); col,row=divmod(i+offset,7); x=25+col*14.7; y=86+row*14.7
        if d.month!=lastmonth:
            text(x,77,d.strftime('%b'),9); lastmonth=d.month
        level=0 if n==0 else 1 if n<=2 else 2 if n<=5 else 3 if n<=10 else 4
        a.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="12" height="12" rx="2" fill="{palette[level]}"><title>{d}: GitHub {g}; LeetCode {l if lc is not None else "unavailable"}</title></rect>')
    text(25,205,f'GitHub: {sum(gh.get(d,0) for d in days):,} contributions'); text(300,205,'LeetCode: '+(f'{sum(lc.get(d,0) for d in days):,} submissions' if lc is not None else 'unavailable'))
    for i,c in enumerate(palette): a.append(f'<rect x="{700+i*15}" y="194" width="12" height="12" rx="2" fill="{c}"/>')
    streak=best=0
    for n in total: streak=streak+1 if n else 0; best=max(best,streak)
    current=0
    for n in reversed(total if total[-1] else total[:-1]):
        if not n: break
        current+=1
    cards=[('GitHub commits',stats['totalCommitContributions']),('PRs opened',stats['totalPullRequestContributions']),('Issues opened',stats['totalIssueContributions']),('PR reviews',stats['totalPullRequestReviewContributions']),('LeetCode solved (all time)',solved if solved is not None else 'N/A'),('Active streak / best',f'{current} / {best} days' if lc is not None else 'N/A')]
    for i,(label,val) in enumerate(cards):
        x=25+(i%3)*263; y=221+(i//3)*55
        a.append(f'<rect x="{x}" y="{y}" width="253" height="48" rx="5" fill="#161b22" stroke="#30363d"/>'); text(x+10,y+15,label,10); text(x+10,y+36,val,18,'#ff526c',700)
    text(25,350,'Updated '+now.strftime('%Y-%m-%d %H:%M UTC')+' | Submissions are not unique solves.'+(' | Heatmap: GitHub only.' if lc is None else ''),10)
    return '\n'.join(a+['</svg>'])
if __name__=='__main__':
    gh,stats=github()
    try: lc,solved=leetcode()
    except Exception: print('LeetCode unavailable; rendering GitHub-only data'); lc=solved=None
    path=pathlib.Path('assets/activity.svg'); path.parent.mkdir(exist_ok=True); path.write_text(render(gh,lc,stats,solved),encoding='utf-8')
