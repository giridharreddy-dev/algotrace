import {loadPyodide} from './pyodide/pyodide.mjs';
const runtime=(async()=>{
  const python=await loadPyodide({indexURL:new URL('./pyodide/',import.meta.url).href});
  python.FS.mkdirTree('/home/pyodide/algotrace');
  for(const file of ['__init__.py','core.py','algorithms.py','extra.py','ai_search.py','dsa_linear.py','trees_graphs.py','design_techniques.py','ai_suite.py','ml_suite.py','sec_net_cs.py']){
    const response=await fetch(new URL(`./python/algotrace/${file}`,import.meta.url));
    if(!response.ok)throw new Error('Python source files are unavailable.');
    python.FS.writeFile(`/home/pyodide/algotrace/${file}`,await response.text(),{encoding:'utf8'});
  }
  python.runPython(`
import sys, json
sys.path.insert(0, '/home/pyodide')
from algotrace.algorithms import run_algorithm, compare_sorts
def _reject_json_constant(token):
    raise ValueError(f'Unsupported JSON constant: {token}.')
def browser_dispatch(path, payload):
    if not isinstance(payload, dict):
        raise ValueError('Request must be an object.')
    if path == '/api/run':
        return run_algorithm(
            payload.get('algorithm'),
            payload.get('values'),
            payload.get('target'),
            grid=payload.get('grid'),
            graph=payload.get('graph'),
            text=payload.get('text'),
            pattern=payload.get('pattern'),
            dataset=payload.get('dataset'),
            params=payload.get('params'),
        )
    if path == '/api/compare':
        return {'results': compare_sorts(payload.get('values'))}
    raise ValueError('Unsupported operation.')
def browser_handle(path, raw_payload):
    try:
        payload = json.loads(raw_payload, parse_constant=_reject_json_constant)
        return json.dumps({'ok': True, 'result': browser_dispatch(path, payload)}, ensure_ascii=False)
    except (ValueError, RecursionError) as error:
        msg = str(error) if not isinstance(error, RecursionError) else 'JSON is nested too deeply.'
        return json.dumps({'ok': False, 'error': msg}, ensure_ascii=False)
    except Exception as error:
        return json.dumps({'ok': False, 'error': f'Unexpected algorithm error ({type(error).__name__}).'}, ensure_ascii=False)
`);
  self.postMessage({type:'ready'});return python;
})();
let queue=Promise.resolve();
self.onmessage=({data})=>{queue=queue.then(async()=>{
  try{
    const python=await runtime;
    python.globals.set('_browser_path',data.path);
    python.globals.set('_browser_payload',JSON.stringify(data.payload));
    const response=JSON.parse(python.runPython("browser_handle(_browser_path,_browser_payload)"));
    if(!response.ok)throw new Error(response.error||'The request could not be completed.');
    self.postMessage({id:data.id,result:response.result});
  }catch(error){self.postMessage({id:data.id,error:String(error.message||error)});}
});};
