const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const origin = 'http://10.0.2.2:8000';
const script = fs.readFileSync(path.resolve(__dirname, '../../main/assets/admin-downloads.js'), 'utf8').replace('__DECO_ORIGIN__', JSON.stringify(origin));
async function harness() {
  let listener, bindings = 0, fetches = [], messages = [], status;
  const actions = [{value: 'export_inquiries'}, {value: 'export_inquiries'}];
  const buttons = [{disabled: false}, {disabled: false}];
  const actionUrl = origin + '/admin/catalog/inquiry/?status=new&city=上海';
  // Named Django action controls shadow the native HTMLFormElement.action property.
  const form = {action: actions[0], method: 'post',
    getAttribute: name => name === 'action' ? '' : name === 'method' ? 'post' : null,
    addEventListener: (_, fn) => { listener = fn; bindings++; },
    querySelectorAll: (q) => q.includes('select') ? actions : buttons};
  class FakeFormData {
    constructor(f, submitter) {
      assert.equal(f, form);
      this.fields = [['csrfmiddlewaretoken','token'], ['_selected_action','7'], ['_selected_action','8'], ['select_across','1'], ...actions.map(a => ['action',a.value])];
      if (submitter) this.fields.push([submitter.name, submitter.value]);
    }
    has(name) { return this.fields.some(p => p[0] === name); }
    append(name,value) { this.fields.push([name,value]); }
  }
  class FakeFileReader {
    readAsDataURL(blob) { blob.arrayBuffer().then(b => {this.result = 'data:application/octet-stream;base64,' + Buffer.from(b).toString('base64'); this.onload();}); }
  }
  let response = () => {
    const r = new Response('PK-test-excel', {headers:{'Content-Type':'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', 'Content-Disposition':'attachment; filename="inquiries.xlsx"'}});
    Object.defineProperty(r,'url',{value: actionUrl});
    return r;
  };
  const context = vm.createContext({location:{origin,pathname:'/admin/catalog/inquiry/',href:actionUrl}, window:{DecoExcel:{postMessage: m=>messages.push(JSON.parse(m))}},document:{querySelector:q=>q==='#changelist-form'?form:{prepend:s=>status=s},createElement:()=>({isConnected:true,style:{},setAttribute(){}})},FormData:FakeFormData,FileReader:FakeFileReader,URL,Blob,Set,Array,Number,Promise,Error,TypeError,decodeURIComponent,fetch:async(u,o)=>{fetches.push([u,o]);return response();}});
  vm.runInContext(script,context); vm.runInContext(script,context);
  assert.equal(bindings,1,'injects only once per document');
  async function submit(index) {let prevented=false;await listener({submitter:{name:'index',value:String(index)},preventDefault(){prevented=true;}});return prevented;}
  actions[0].value=''; actions[1].value='export_inquiries';
  assert.equal(await submit(0),false);assert.equal(fetches.length,0,'non-export action remains normal');
  assert.equal(await submit(1),true);assert.equal(fetches.length,1);assert.equal(messages.length,1);
  const [url,options]=fetches[0];assert.equal(url,new URL(actionUrl).href);assert.equal(options.method,'POST');assert.equal(options.credentials,'same-origin');
  assert.deepEqual(options.body.fields,[['csrfmiddlewaretoken','token'],['_selected_action','7'],['_selected_action','8'],['select_across','1'],['action',''],['action','export_inquiries'],['index','1']]);
  assert.equal(messages[0].type,'saveExcel');assert.equal(Buffer.from(messages[0].base64,'base64').toString(),'PK-test-excel');
  assert.equal(await submit(1),true);assert.equal(fetches.length,1,'duplicate export suppressed while chooser pending');
  context.window.__decoExcelDownloads.complete('saved',false);assert(buttons.every(b=>!b.disabled));
  actions[0].value='export_inquiries'; actions[1].value='';
  assert.equal(await submit(0),true);assert.equal(messages.length,2,'top submitter chooses top action');
  context.window.__decoExcelDownloads.complete('cancelled',false);
  response=()=>{const r=new Response('login page',{headers:{'Content-Type':'text/html'}});Object.defineProperty(r,'url',{value:actionUrl});return r;};
  await submit(0);assert.equal(messages.length,2,'HTML never reaches bridge');assert.match(status.textContent,/Excel/);assert(buttons.every(b=>!b.disabled));
  response=()=>{const r=new Response('x',{headers:{'Content-Type':'application/vnd.ms-excel','Content-Disposition':'attachment; filename=a.xls','Content-Length':String(20*1024*1024+1)}});Object.defineProperty(r,'url',{value:actionUrl});return r;};
  await submit(0);assert.equal(messages.length,2,'oversize never reaches bridge');assert.match(status.textContent,/20 MiB/);assert(buttons.every(b=>!b.disabled));

}
test('Django named action preserves POST URL, fields, index and safe Excel handling', harness);
