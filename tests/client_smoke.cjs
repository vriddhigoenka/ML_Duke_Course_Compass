/* AI-generated DOM emulation tests, not a real browser or visual test.
 * Optional: npm install --prefix /private/tmp/compass-ui-check jsdom
 * NODE_PATH=/private/tmp/compass-ui-check/node_modules node tests/client_smoke.cjs
 * HTTP is mocked with the actual separately verified HTTP smoke response fixtures.
 */
const {JSDOM}=require('jsdom');
const fs=require('node:fs');
const assert=require('node:assert/strict');
const catalog=fs.existsSync('data/processed/api_catalog_check.json')?JSON.parse(fs.readFileSync('data/processed/api_catalog_check.json')):{courses:JSON.parse(fs.readFileSync('data/processed/courses.json')),semantic:true,neural:true,candidates:131,cold_seconds:0,api_enabled:false};
if(!catalog.career_presets)catalog.career_presets=JSON.parse(fs.readFileSync('docs/career_presets.json'));
const smoke=JSON.parse(fs.readFileSync('data/evaluation/http_smoke.json'));
const evaluation=JSON.parse(fs.readFileSync('data/evaluation/results.json'));
const training=JSON.parse(fs.readFileSync('data/reranker/experiments/results.json'));
if(fs.existsSync('data/reranker/human_audit.json')){const audit=JSON.parse(fs.readFileSync('data/reranker/human_audit.json'));training.human_audit={summary:audit.summary,scope:audit.scope};}
const html=fs.readFileSync('src/web/index.html','utf8');
const script=fs.readFileSync('src/web/app.js','utf8');
const settle=async()=>{for(let i=0;i<8;i++)await new Promise(resolve=>setImmediate(resolve))};
async function load(saved=null,semantic=true){
 const dom=new JSDOM(html,{url:'http://127.0.0.1:8501',runScripts:'outside-only'});
 const w=dom.window;
 if(saved)w.localStorage.setItem('duke-course-compass-v1',saved);
 w.fetch=async(path,options)=>{
  let data;
  if(path==='/api/catalog')data={...catalog,semantic};
  else if(path==='/api/recommend')data=smoke.first;
  else if(path==='/api/inspect')data=smoke.comparison;
  else if(path==='/api/evaluation')data=evaluation;
  else if(path==='/api/training')data=training;
  else throw new Error('Unexpected endpoint '+path);
  return {ok:true,json:async()=>JSON.parse(JSON.stringify(data))};
 };
 w.eval(script);await settle();return dom;
}
async function main(){
 let dom=await load(),d=dom.window.document;
 const el=id=>d.getElementById(id);
 assert.equal(el('boot').hidden,true);
 assert.equal(el('careerPresets').querySelectorAll('button').length,3);
 d.querySelector('[data-career=\"quant-developer\"]').click();
 assert.match(el('goal').value,/quantitative development/);
 assert.equal(el('careerInfo').hidden,false);
 assert.match(el('careerInfo').textContent,/hiring or degree requirements/);
 const careerSaved=JSON.parse(dom.window.localStorage.getItem('duke-course-compass-v1'));
 assert.equal(careerSaved.careerPreset,'quant-developer');
 const restoredCareer=await load(JSON.stringify(careerSaved));
 assert.equal(restoredCareer.window.document.querySelector('[data-career=\"quant-developer\"]').getAttribute('aria-pressed'),'true');
 assert.match(restoredCareer.window.document.getElementById('goal').value,/quantitative development/);
 restoredCareer.window.close();
 el('goal').value='My own custom learning goal';el('goal').dispatchEvent(new dom.window.Event('input'));
 assert.equal(el('careerInfo').hidden,true);
 d.querySelector('[data-preset="ai"]').click();
 assert.match(el('goal').value,/machine learning/);
 for(const code of ['COMPSCI 201','COMPSCI 250D']){
  el('courseSearch').value=code;el('courseSearch').dispatchEvent(new dom.window.Event('input'));
  const button=Array.from(el('searchResults').querySelectorAll('button')).find(x=>x.textContent.startsWith(code+' ·'));
  assert.ok(button);button.click();
 }
 assert.equal(el('completed').querySelectorAll('button').length,2);
 el('discover').click();await settle();
 assert.equal(el('cards').querySelectorAll('.courseCard').length,5);
 assert.equal(el('cards').querySelectorAll('thead th[scope="col"]').length,4);
 assert.equal(el('cards').querySelectorAll('.courseEvidence').length,5);
 assert.match(el('cards').querySelector('.courseEvidence').textContent,/CSV row/);
 assert.equal(el('cards').querySelector('table').getAttribute('data-kind'),'results');
 assert.equal(el('discover').disabled,false);
 el('cards').querySelectorAll('.saveButton')[0].click();
 el('cards').querySelectorAll('.saveButton')[1].click();
 assert.equal(el('count').textContent,'2');
 el('shortlistTab').click();
 assert.equal(el('savedCards').querySelectorAll('thead th').length,2);
 el('compareControls').querySelector('button').click();await settle();
 assert.equal(el('comparison').querySelectorAll('.courseCard').length,2);
 assert.equal(el('comparison').querySelectorAll('.compareTable thead th[scope="col"]').length,3);
 assert.equal(el('comparison').querySelectorAll('.compareTable tbody th[scope="row"]').length,6);
 assert.match(el('comparison').textContent,/Appears satisfied/);
 const saved=dom.window.localStorage.getItem('duke-course-compass-v1');
 assert.equal(JSON.parse(saved).shortlist.length,2);
 dom.window.close();
 dom=await load(saved);d=dom.window.document;
 assert.equal(el('count').textContent,'2');
 assert.match(el('goal').value,/machine learning/);
 assert.equal(el('completed').querySelectorAll('button').length,2);
 el('shortlistTab').click();el('savedCards').querySelector('.saveButton').click();
 assert.equal(el('count').textContent,'1');
 el('howTab').click();await settle();
 assert.equal(el('evaluation').querySelectorAll('table tr').length,13);
 assert.equal(el('trainingEvaluation').querySelectorAll('table tr').length,9);
 if(training.human_audit)assert.match(el('trainingEvaluation').textContent,/24 training\/validation pairs, 21 exact grade agreements \(87\.5%\)/);
 dom.window.close();
 dom=await load(null,false);d=dom.window.document;
 assert.equal(el('method').value,'lexical');
 assert.equal(Array.from(el('method').options).filter(x=>x.disabled).length,3);
 assert.equal(el('mode').textContent,'Words only');
 dom.window.close();
 fs.writeFileSync('data/evaluation/client_smoke.json',JSON.stringify({status:'passed',
  checks:['catalog initialization','preset goal','completed searchable selection','five tabular results with expandable source evidence','two-column saved-course table','attribute comparison table with row/column headers','shortlist save/remove','comparison with preparation','profile/shortlist restoration from localStorage','actual evaluation table rendering','explicit lexical-only controls'],
  scope:'jsdom DOM emulation with mocked HTTP fixtures from actual HTTP smoke. Not a visual/browser test or proof of real browser persistence.'},null,2));
 console.log('Client DOM smoke passed: profile, shortlist, restoration, comparison, evaluation, lexical-only controls.');
}
main().catch(e=>{console.error(e);process.exitCode=1});
