import {mkdirSync} from 'node:fs'
import {chromium} from 'playwright'
import {createServer} from 'vite'
import {spawn} from 'node:child_process'
import assert from 'node:assert/strict'
mkdirSync('output/playwright/runs',{recursive:true})
const api=spawn(process.platform==='win32'?'.venv/Scripts/python.exe':'.venv/bin/python',['-m','uvicorn','server:app','--port','8091'],{env:{...process.env,SARVAM_API_KEY:''},stdio:'inherit'})
const server=await createServer({configFile:false,server:{host:'127.0.0.1',proxy:{'/api':'http://127.0.0.1:8091'}}})
let browser
try{
 await server.listen()
 browser=await chromium.launch({channel:'chrome',args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream']})
 for(let i=0;i<200;i++){try{if((await fetch('http://127.0.0.1:8091/api/config')).ok)break}catch{}await new Promise(r=>setTimeout(r,300))}
 for(const width of [1440,390,320]){
 const p=await browser.newPage({viewport:{width,height:940}})
 p.setDefaultTimeout(30000)
 await p.goto(server.resolvedUrls.local[0],{waitUntil:'domcontentloaded'})
 await p.locator('h1').waitFor()
 await p.evaluate(()=>document.fonts.ready)
 const shot=async n=>p.screenshot({path:'output/playwright/runs/voice-'+n+'-'+width+'.png',fullPage:true})
 await shot('start')
 async function ask(q){
 await p.locator('input[aria-label=Question]').fill(q)
 await Promise.all([p.waitForResponse(r=>r.url().endsWith('/turn')),p.keyboard.press('Enter')])
 await p.locator('input:enabled').first().waitFor()
 }
 await ask('Mera refund abhi tak kyun nahi aaya?')
 await p.getByText('₹999 outstanding').waitFor()
 await shot('case')
 await p.locator('.node').last().click()
 await p.getByText(/Demo bank/).waitFor()
 await p.keyboard.press('Escape')
 await ask('haan')
 assert.match(await p.locator('textarea').inputValue(),/999/)
 await ask('case 8888')
 await p.getByText('Follow the evidence').waitFor()
 assert.equal(await p.locator('.node,textarea').count(),0)
 assert(!((await p.locator('body').innerText()).includes('₹')))
 await ask('haan')
 assert.equal(await p.locator('textarea').count(),0)
 await ask('case १०४३')
 await ask('draft')
 await p.getByText('More evidence needed',{exact:false}).waitFor()
 assert.equal(await p.locator('textarea').count(),0)
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
 await p.getByText('Promise + statement').click()
 await p.getByText('₹999 outstanding').waitFor()
 await p.locator('.node').last().click()
 assert.match(await p.locator('dialog a').getAttribute('href'),/statement#page=1/)
 await p.keyboard.press('Escape')
 await p.getByText('Promise only',{exact:true}).click()
 await p.getByText('More evidence needed',{exact:false}).waitFor()
 assert(!(await p.locator('body').innerText()).includes('₹'))
 await p.close()
 console.log(width,'passed')
 }
 const clip=await browser.newPage()
 await clip.route('**/api/config',r=>r.fulfill({json:{voice:true,realtime:false}}))
 await clip.route('**/api/transcribe',r=>r.fulfill({json:{text:'Mera refund?',origin:'mocked'}}))
 await clip.goto(server.resolvedUrls.local[0])
 await clip.getByText('Record question',{exact:true}).click()
 await clip.getByText('Finish recording',{exact:true}).click()
 await clip.getByText(/mocked transcript/).waitFor()
 assert.equal(await clip.locator('input[aria-label=Question]').inputValue(),'Mera refund?')
 console.log('Saaras UI passed (fake mic, mocked API)')
}finally{api.kill();await browser?.close();await server.close()}