import {createServer} from 'node:http'
import {readFileSync, createReadStream} from 'node:fs'
import {execFile} from 'node:child_process'
import {promisify} from 'node:util'
import {fileURLToPath} from 'node:url'

process.chdir(fileURLToPath(new URL('.',import.meta.url)))
const execute = promisify(execFile)
const report = readFileSync('app/report.html','utf8')
const archive = readFileSync('app/index.html','utf8')
const safe = data => JSON.stringify(data).replaceAll('<','\\u003c')
let current
async function reload(){
  const {stdout} = await execute('python3',['tracker.py',...process.argv.slice(2)],{maxBuffer:128*1024*1024})
  current = JSON.parse(stdout)
}
await reload()
let updating
createServer(async (req,res)=>{
  res.setHeader('Cache-Control','no-store')
  res.setHeader('Content-Type','text/html; charset=utf-8')
  if(req.url==='/'){
    try {
      updating ??= reload().finally(()=>{updating=null})
      await updating
    } catch(error){
      console.error(error)
      res.writeHead(500).end('Check the tracker terminal for validation errors.')
      return
    }
    const rows = Object.entries(current.games).map(([id,{meta}])=>({id,...meta}))
    return res.end(archive.replace('/*ARCHIVE*/',()=>safe({rows,pending:current.pending})))
  }
  const route = /^\/match\/([a-z0-9-]+)(?:\/(frames.js|players.csv|events.csv|home.jpg|away.jpg))?$/.exec(req.url)
  if(!route || !Object.hasOwn(current.games,route[1])) return res.writeHead(404).end()
  const [,id,file] = route
  if(file){
    res.setHeader('Content-Type',file.endsWith('js')?'text/javascript':file.endsWith('jpg')?'image/jpeg':'text/csv')
    const stream=createReadStream('matches/'+id+'/'+file)
    stream.on('error',()=>res.writeHead(404).end())
    return stream.pipe(res)
  }
  const {profiles,positions,categories}=current
  res.end(report.replace('/*GAME*/',()=>safe({...current.games[id],id,profiles,positions,categories})))
}).listen(4173,'127.0.0.1',()=>console.log('FC Tracker · http://127.0.0.1:4173'))
