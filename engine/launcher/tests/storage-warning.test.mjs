import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { stripTypeScriptTypes } from 'node:module'

// Exercise the shipped click handler through to the native boundary without
// opening Windows dialogs, installing runtimes or starting a game.
const read = path => readFileSync(new URL('../src/' + path, import.meta.url), 'utf8')
const shell = read('shell.ts')
const system = read('pages/system.ts')
function fn(text, name) {
  const start = text.search(new RegExp('^(?:export )?(?:async )?function ' + name + '\\(', 'm'))
  assert.ok(start >= 0, name)
  const end = text.indexOf('\n}', start)
  assert.ok(end > start)
  return text.slice(start, end + 2).replace(/^export /, '')
}
const modal = read('pages/storage-warning.ts')
const code = stripTypeScriptTypes([
  fn(modal,'storageWarning'), fn(modal,'confirmStorageWarning'),
  fn(system,'storagePlayAvailable'), fn(system,'storagePlayReady'), fn(system,'playWithStorageWarning'),
  fn(shell,'launchProcess'), fn(shell,'runAction')
].join('\n'))
async function click(choice, extra=[], opts={}) {
  const calls=[]
  const ok = id => ({ id, status:'ok' })
  const state={ready:true, config:{}, setupRevision:1, boot:{platform:{
    actions:['play'], requiredChecks:['cpu','gamefiles','shader-folder','shaders']
  }},setupChecks:[ok('gamefiles'),ok('shaders'),...extra]}
  let shown=0
  const env={state, getLanguage:()=> 'ru', pathsReady:()=>opts.paths!==false, isBusyProcess:()=>false,
    requiredSetupFailure:()=>opts.runner, updateChrome(){}, setNotice(err){if(err)throw err},
    flushPendingWrites:async()=>opts.duringFlush?.(state),
    invoke:async(name,args)=>calls.push([name,args.kind]),
    document:{querySelector:()=>null,body:{append(){}},createElement(tag){
      assert.equal(tag,'dialog')
      return {setAttribute(){},addEventListener(name,cb){this.close=cb},remove(){},
        showModal(){
          shown++
          assert.match(this.innerHTML,/Всё равно запустить/)
          assert.match(this.innerHTML,/value="cancel" autofocus/)
          opts.duringDialog?.(state)
          this.returnValue=choice
          this.close()
        }}
    }}}
  const run = new Function(...Object.keys(env),code+'\nreturn runAction')(...Object.values(env))
  await run('storage-play')
  return {calls,shown}
}
const page={id:'pagefile',status:'warn',detail:'System managed, but only 13.6 GB free on C:.'}
const disk={id:'memory',status:'warn',detail:'32 GB RAM. Only 14 GB free on the shader cache drive: keep at least 20 GB free.'}
test('System consent requests one ordinary play and no Windows fix', async()=>{
  assert.match(system,/data-action="storage-play"/)
  for(const warnings of [[disk],[page],[disk,page]]){
    assert.deepEqual(await click('confirm',warnings),{calls:[['start_process','play']],shown:1})
  }
})
test('Cancel, Escape and closed dialog never start',async()=>{
  for(const choice of ['cancel','',undefined])assert.deepEqual(await click(choice,[page]),{calls:[],shown:1})
})
test('Mandatory failures, unrelated warnings and low RAM alone are ineligible',async()=>{
  for(const id of ['gamefiles','cpu','shaders','shader-folder','pagefile']){
    assert.deepEqual(await click('confirm',[disk,{id,status:'bad'}]),{calls:[],shown:0})
  }
  for(const warnings of [[],[{id:'gpu',status:'warn'}],[{id:'memory',status:'warn',detail:'8 GB RAM.'}]]){
    assert.deepEqual(await click('confirm',warnings),{calls:[],shown:0})
  }
  assert.equal((await click('confirm',[page],{paths:false})).calls.length,0)
  assert.equal((await click('confirm',[page],{runner:true})).calls.length,0)
})
test('A check changing during consent or the configuration flush cancels launch',async()=>{
  for(const key of ['duringDialog','duringFlush']){
    const result=await click('confirm',[disk],{[key]:s=>s.setupChecks.push({id:'gamefiles',status:'bad'})})
    assert.deepEqual(result,{calls:[],shown:1})
  }
})
