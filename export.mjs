import {execFileSync} from 'node:child_process'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const data=JSON.parse(execFileSync('python3',['tracker.py',...process.argv.slice(2)],{maxBuffer:128*1024*1024}))
const {profiles,positions,categories,pending,games}=data
const safe=data=>JSON.stringify(data).replaceAll('<','\\u003c')
const rows=Object.entries(games).map(([id,{meta}])=>({id,...meta}))
const home=readFileSync('app/index.html','utf8').replace('/*ARCHIVE*/',()=>safe({rows,pending}))
writeFileSync('Matches.html',home.replace('/match/${encodeURIComponent(m.id)}','matches/${encodeURIComponent(m.id)}/report.html'))
for(const [id,game] of Object.entries(games)){
 const template=readFileSync('app/report.html','utf8').replaceAll("'/match/'+D.id+'/", "'./").replaceAll('/match/\'+D.id+\'/','./').replace('href="/"','href="../../Matches.html"')
 writeFileSync('matches/'+id+'/report.html',template.replace('/*GAME*/',()=>safe({...game,id,profiles,positions,categories})))
}
