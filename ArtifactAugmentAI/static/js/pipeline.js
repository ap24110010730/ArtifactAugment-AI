(() => {
  const $ = id => document.getElementById(id); if (!$('jobsTable')) return;
  const escape = window.ArtifactAugment.escape;
  const labels = ['Image upload','Image validation','Preprocessing','Lighting augmentation','Geometric augmentation','Dataset generation','Quality validation','Complete'];
  const stages = ['image_upload','image_validation','preprocessing','lighting_augmentation','geometric_augmentation','dataset_generation','quality_validation','complete'];
  let chosenJob = null;
  const terminal = status => ['completed','completed_with_errors','failed'].includes(status);
  const timeText = value => value ? new Date(value).toLocaleTimeString() : '—';
  function stageState(job, stage) {
    const recorded = job.stages?.[stage];
    if (recorded && recorded.status) return recorded;
    const event = (job.logs || []).find(log => log.stage === stage);
    if (event && terminal(job.status)) return {status:event.level === 'error' ? 'failed' : 'completed', started_at:event.time, finished_at:event.time, message:event.message};
    if (event) return {status:stage === job.current_stage ? 'running' : 'completed', started_at:event.time, message:event.message};
    return {status:'pending', message:'Waiting'};
  }
  function renderJob(job) {
    chosenJob = job; $('pipelineJobTitle').textContent = `Batch ${job.id.slice(0,10)} · ${job.total} image${job.total===1?'':'s'}`;
    const badge=$('pipelineStatus'); badge.textContent=job.status.replaceAll('_',' ').toUpperCase(); badge.className=`job-status-badge ${job.status}`;
    $('pipelineVisual').innerHTML = `<div class="pipeline-nodes">${stages.map((stage,index)=>{
      const state=stageState(job,stage), status=state.status || 'pending';
      const icon=status==='completed'?'✓':status==='failed'?'!':String(index+1).padStart(2,'0');
      const timing=state.duration_seconds!=null?`${state.duration_seconds}s`:timeText(state.started_at);
      const nodeClass=status==='completed'?'complete':status==='running'?'active':status;
      return `<div class="pipeline-node ${nodeClass}" title="${escape(state.message||'')}"><i>${icon}</i><span>${labels[index]}</span><small>${escape(status.toUpperCase())}${timing!=='—'?` · ${escape(timing)}`:''}</small></div>`;
    }).join('')}</div><div class="pipeline-log-lines">${(job.logs||[]).slice(-12).map(log=>`<div class="log-line"><b>${new Date(log.time).toLocaleTimeString()}</b> · ${escape(log.stage.replaceAll('_',' '))} · ${escape(log.message)}</div>`).join('')}</div>`;
    const generated=(job.result?.generated||[]).length;
    const items=job.result?.items||[], failed=items.filter(item=>item.status==='failed').length, successful=items.filter(item=>item.status==='completed').length;
    $('pipelineSummary').innerHTML=`<span>STATUS <strong>${escape(job.status.toUpperCase())}</strong></span><span>INPUTS <strong>${job.total}</strong></span><span>SUCCEEDED <strong>${successful}</strong></span><span>FAILED <strong>${failed}</strong></span><span>VARIATIONS <strong>${generated}</strong></span><span>DURATION <strong>${job.duration_seconds==null?'In progress':`${job.duration_seconds}s`}</strong></span><span>STARTED <strong>${new Date(job.started_at).toLocaleString()}</strong></span>`;
  }
  function renderJobs(jobs) {
    $('jobHistoryCount').textContent=`${jobs.length} RECORDED JOB${jobs.length===1?'':'S'}`;
    if (!jobs.length) { $('jobsTable').innerHTML='<div class="job-empty">No jobs have been recorded yet.</div>'; $('pipelineVisual').innerHTML='<div class="pipeline-empty"><span>⌁</span><strong>Job activity will be recorded here.</strong><small>Start an augmentation batch to see live stage states and timestamps.</small><a class="text-link" href="/studio">Go to the studio →</a></div>'; return; }
    $('jobsTable').innerHTML=`<div class="job-table-head"><span>JOB</span><span>STARTED</span><span>FILES</span><span>STATUS</span><span>TIME</span></div>${jobs.map(job=>`<div class="job-row" data-job="${job.id}" tabindex="0" role="button"><span class="mono">${job.id.slice(0,12)}</span><span>${new Date(job.started_at).toLocaleString()}</span><span>${job.completed}/${job.total}</span><span class="job-status-badge ${job.status}">${job.status.replaceAll('_',' ')}</span><span class="mono">${job.duration_seconds==null?'—':`${job.duration_seconds}s`}</span></div>`).join('')}`;
    $('jobsTable').querySelectorAll('.job-row').forEach(row=>row.addEventListener('click',()=>loadJob(row.dataset.job)));
    if (!chosenJob || !jobs.some(job=>job.id===chosenJob.id)) renderJob(jobs[0]);
  }
  async function loadJob(id) { try { const response=await fetch(`/api/jobs/${id}`), job=await response.json(); if(response.ok) renderJob(job); } catch (_) {} }
  async function refresh() {
    try { const response=await fetch('/api/jobs'), jobs=await response.json(); renderJobs(jobs); if(chosenJob && ['queued','running'].includes(chosenJob.status)) await loadJob(chosenJob.id); }
    catch(error) { $('jobsTable').innerHTML=`<div class="job-empty">${escape(error.message)}</div>`; }
  }
  refresh(); window.setInterval(refresh,1800);
})();
