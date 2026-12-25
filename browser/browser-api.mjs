let worker,ready=false,sequence=0;
const pending=new Map();
function resetWorker(reasonMessage){
  for(const request of pending.values()){
    clearTimeout(request.timer);
    if(request.cleanupAbort)request.cleanupAbort();
    const err=new Error(reasonMessage);
    if(request.isCancel)err.name='AbortError';
    request.reject(err);
  }
  pending.clear();
  if(worker){
    worker.terminate();
    worker=null;
  }
  ready=false;
}
function startWorker(){
  if(worker)return;
  worker=new Worker(new URL('./engine-worker.mjs',import.meta.url),{type:'module'});
  worker.onmessage=({data})=>{
    if(data.type==='ready'){ready=true;return;}
    const request=pending.get(data.id);if(!request)return;
    clearTimeout(request.timer);
    if(request.cleanupAbort)request.cleanupAbort();
    pending.delete(data.id);
    if(data.error)request.reject(new Error(data.error));else request.resolve(data.result);
  };
  worker.onerror=()=>{resetWorker('Browser Python could not start or crashed. Refresh and try again.');};
}
export function browserRequest(path,payload,options={}){
  if(!['/api/run','/api/compare'].includes(path))return Promise.reject(new Error('Unsupported browser operation.'));
  const signal=options?.signal||null;
  if(signal?.aborted){
    const err=new Error('Execution cancelled.');
    err.name='AbortError';
    return Promise.reject(err);
  }
  startWorker();
  const statusEl=typeof document!=='undefined'?document.getElementById('status'):null;
  if(!ready&&statusEl)statusEl.textContent='Starting browser Python…';
  const defaultTimeout=ready?30000:120000;
  const timeoutMs=Number.isFinite(options?.timeoutMs)&&options.timeoutMs>0?options.timeoutMs:defaultTimeout;
  return new Promise((resolve,reject)=>{
    const id=++sequence;
    let onAbort=null;
    const cleanupAbort=()=>{
      if(signal&&onAbort){
        signal.removeEventListener('abort',onAbort);
        onAbort=null;
      }
    };
    const timer=setTimeout(()=>{
      pending.delete(id);
      cleanupAbort();
      const timeoutMsg=ready?'Algorithm execution timed out in browser Python. Python worker was restarted.':'Python startup took too long. Refresh and check your connection.';
      reject(new Error(timeoutMsg));
      resetWorker(timeoutMsg);
    },timeoutMs);
    if(signal){
      onAbort=()=>{
        if(!pending.has(id))return;
        pending.delete(id);
        clearTimeout(timer);
        cleanupAbort();
        const abortErr=new Error('Execution cancelled.');
        abortErr.name='AbortError';
        reject(abortErr);
        resetWorker('Browser Python worker reset after cancellation.');
      };
      signal.addEventListener('abort',onAbort,{once:true});
    }
    pending.set(id,{resolve,reject,timer,cleanupAbort});
    worker.postMessage({id,path,payload});
  });
}
