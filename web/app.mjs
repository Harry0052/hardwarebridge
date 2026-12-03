const q=s=>document.querySelector(s);
const labels=['Recorded','Missing','Stale','Out of range'];
const explain=v=>v?'Degraded':'Not degraded';
try {
  const response=await fetch('./reports.json',{signal:AbortSignal.timeout(10000)});
  if(!response.ok)throw new Error('evidence missing');
  const reports=await response.json();
  function render(){
    const key=q('#case').value+'-'+q('#build').value;
    const evidence=reports[key];
    q('#verdict').textContent=evidence.first_violation_ms===null
      ? 'Pass: no invariant violation across '+evidence.count.toLocaleString()+' polls.'
      : 'First invariant violation: '+evidence.first_violation_ms.toLocaleString()+' ms.';
    q('tbody').replaceChildren(...evidence.first.map(row=>{
      const tr=document.createElement('tr');
      if(row.expected_degraded!==row.degraded) tr.classList.add('mismatch');
      for(const v of [row.tick_ms+' ms',row.source_hour,row.original===null?'Not recorded':(row.original/10).toFixed(1),labels[row.status],explain(row.expected_degraded),explain(row.degraded)]){
        const td=document.createElement('td');td.textContent=v;tr.append(td);
      }
      return tr;
    }));
    q('#download').href='./'+key+'.jsonl';
  }
  q('form').addEventListener('submit',e=>e.preventDefault());
  for(const k of ['#case','#build'])q(k).addEventListener('change',render);
  render();
} catch {
  q('#verdict').textContent='Host evidence could not be loaded.';
}
