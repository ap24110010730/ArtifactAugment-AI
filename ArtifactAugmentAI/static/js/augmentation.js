(() => {
  const $ = id => document.getElementById(id);
  const input = $('imageInput'), dropzone = $('dropzone'), list = $('selectedList'), stage = $('imageStage');
  if (!input) return;
  let selected = [], polling = false;
  const escape = window.ArtifactAugment.escape;
  const prettyBytes = bytes => bytes < 1024 * 1024 ? `${(bytes / 1024).toFixed(0)} KB` : `${(bytes / 1048576).toFixed(1)} MB`;
  function renderSelected() {
    if (!selected.length) {
      list.innerHTML = '<div class="empty-upload"><span>＋</span><p>Selected images will appear here.</p></div>';
      stage.innerHTML = '<div class="stage-empty"><span class="stage-cross">＋</span><strong>Your image will appear here</strong><small>Choose a source image to preview its detail.</small></div>';
      $('previewName').textContent = 'Waiting for an image'; $('previewMeta').textContent = '—'; $('previewSize').textContent = 'NO IMAGE SELECTED';
      return;
    }
    list.innerHTML = selected.map((file, index) => `<div class="selected-file"><img src="${URL.createObjectURL(file)}" alt=""><div><strong title="${escape(file.name)}">${escape(file.name)}</strong><small>${prettyBytes(file.size)}</small></div><button type="button" data-remove="${index}" aria-label="Remove ${escape(file.name)}">×</button></div>`).join('');
    const first = selected[0]; const url = URL.createObjectURL(first);
    stage.innerHTML = `<img src="${url}" alt="Preview of ${escape(first.name)}">`;
    $('previewName').textContent = first.name; $('previewMeta').textContent = `${prettyBytes(first.size)} · ${selected.length} source${selected.length === 1 ? '' : 's'}`;
    const image = new Image(); image.onload = () => { $('previewSize').textContent = `${image.naturalWidth} × ${image.naturalHeight} PX`; }; image.src = url;
    list.querySelectorAll('[data-remove]').forEach(button => button.addEventListener('click', event => {
      event.preventDefault(); selected.splice(Number(button.dataset.remove), 1); renderSelected();
    }));
  }
  function addFiles(files) {
    const rejected = [];
    for (const file of files) {
      if (!/\.(jpe?g|png|webp)$/i.test(file.name) || !['image/jpeg','image/png','image/webp'].includes(file.type)) { rejected.push(`${file.name}: JPG, JPEG, PNG or WebP only`); continue; }
      if (file.size > 16 * 1024 * 1024) { rejected.push(`${file.name}: larger than 16 MB`); continue; }
      if (selected.length >= 24) { rejected.push('Only 24 images can be processed per batch.'); break; }
      if (!selected.some(existing => existing.name === file.name && existing.size === file.size && existing.lastModified === file.lastModified)) selected.push(file);
    }
    renderSelected();
    if (rejected.length) window.ArtifactAugment.toast(rejected.join(' · '), 'error');
  }
  input.addEventListener('change', () => { addFiles(input.files); input.value = ''; });
  ['dragenter','dragover'].forEach(eventName => dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.add('dragging'); }));
  ['dragleave','drop'].forEach(eventName => dropzone.addEventListener(eventName, event => { event.preventDefault(); dropzone.classList.remove('dragging'); }));
  dropzone.addEventListener('drop', event => addFiles(event.dataTransfer.files));

  const pct = (id, display, transform) => { const el = $(id); const output = $(display); const update = () => output.textContent = transform(el.value); el.addEventListener('input', update); update(); };
  pct('brightness','brightnessValue',v => `${v}%`); pct('contrast','contrastValue',v => `${v}%`);
  pct('illumination','illuminationValue',v => `${v}%`); pct('rotation','rotationValue',v => `${v}°`);
  pct('perspective','perspectiveValue',v => `${v}%`);
  pct('probability','probabilityValue',v => `${v}%`);
  $('gamma').addEventListener('input', event => { const t = Number(event.target.value) / 100; $('gammaValue').textContent = `${(0.55 + t*.45).toFixed(2)} – ${(1.05 + t*.45).toFixed(2)}`; });
  $('variationMinus').addEventListener('click', () => $('variationCount').value = Math.max(1, Number($('variationCount').value) - 1));
  $('variationPlus').addEventListener('click', () => $('variationCount').value = Math.min(16, Number($('variationCount').value) + 1));
  $('variationCount').addEventListener('change', () => $('variationCount').value = Math.max(1, Math.min(16, Math.round(Number($('variationCount').value) || 1))));

  function showJob(job) {
    const box = $('jobProgress'); box.hidden = false;
    const badge = $('jobStatus'); badge.textContent = job.status.replaceAll('_',' ').toUpperCase(); badge.className = `job-status-badge ${job.status}`;
    $('jobTitle').textContent = job.status === 'completed' || job.status === 'completed_with_errors' ? 'Batch processing finished' : 'Processing image batch';
    $('progressFill').style.width = `${job.progress_percent}%`; $('progressPercent').textContent = `${job.progress_percent}%`;
    $('progressStage').textContent = `${(job.current_stage || 'queued').replaceAll('_',' ')} · ${job.completed} of ${job.total} files complete`;
    const stages = ['image_upload','image_validation','preprocessing','lighting_augmentation','geometric_augmentation','dataset_generation','quality_validation','complete'];
    const active = Math.max(0, stages.indexOf(job.current_stage));
    $('stageChips').innerHTML = stages.map((name, i) => `<span class="stage-chip ${i < active ? 'done' : i === active ? 'active' : ''}">${escape(name.replaceAll('_',' ').toUpperCase())}</span>`).join('');
    const logs = job.logs || []; $('logCount').textContent = `${logs.length} event${logs.length === 1 ? '' : 's'}`;
    $('logList').innerHTML = logs.slice(-80).map(log => `<div class="log-line"><b>${new Date(log.time).toLocaleTimeString()}</b> · ${escape(log.stage.replaceAll('_',''))} · ${escape(log.message)}</div>`).join('');
    if (['completed','completed_with_errors','failed'].includes(job.status)) showResults(job);
  }
  function showResults(job) {
    const generated = job.result?.generated || []; const items = job.result?.items || [];
    $('resultsPanel').hidden = false;
    $('resultSummary').textContent = `${generated.length} image${generated.length === 1 ? '' : 's'} generated in ${job.duration_seconds ?? 0}s · ${items.filter(item => item.status === 'failed').length} input failures · quality indicators require visual review.`;
    $('resultGrid').innerHTML = generated.map((image,index) => {
      const issues = image.quality?.issues || [];
      return `<article class="result-card" style="animation-delay:${Math.min(index*35,350)}ms"><div class="compare-frame"><img loading="lazy" src="/api/images/${image.original_id}/file" alt="Original source image"><img class="compare-after" style="clip-path:inset(0 50% 0 0)" loading="lazy" src="${image.preview_url}" alt="Generated variation ${index+1}"><span class="compare-label compare-before">BEFORE</span><span class="compare-label compare-after-label">AFTER</span></div><label class="compare-slider-label">Compare source <input class="compare-slider" type="range" min="0" max="100" value="50" aria-label="Reveal original or generated image"></label><div class="result-card-meta"><strong>${escape(image.transformation || 'Variation')}</strong><span>${image.width} × ${image.height} px · seed ${image.seed}</span>${issues.length ? `<span class="quality-flags">Review: ${escape(issues.join(' '))}</span>` : '<span>Automated indicators passed · human review recommended</span>'}<a href="${image.preview_url}" download="${escape(image.filename)}">Download image ↓</a></div></article>`;
    }).join('') || '<div class="job-empty">No variations were generated. Review the job log for per-image errors.</div>';
    $('resultGrid').querySelectorAll('.compare-slider').forEach(slider=>slider.addEventListener('input',()=>{const after=slider.closest('.result-card').querySelector('.compare-after');after.style.clipPath=`inset(0 ${100-slider.value}% 0 0)`;}));
    if (job.status === 'completed') window.ArtifactAugment.toast(`${generated.length} variations generated successfully.`, 'success');
    if (job.status === 'completed_with_errors') window.ArtifactAugment.toast('The batch finished with image-level errors. Review its processing log.', 'error');
  }
  async function pollJob(id) {
    if (polling) return; polling = true;
    try {
      let done = false;
      while (!done) {
        const response = await fetch(`/api/jobs/${encodeURIComponent(id)}`); const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Could not retrieve processing status.');
        showJob(data); done = ['completed','completed_with_errors','failed'].includes(data.status);
        if (!done) await new Promise(resolve => setTimeout(resolve, 750));
      }
      window.dispatchEvent(new Event('artifactaugment:stats-updated'));
    } catch (error) { window.ArtifactAugment.toast(error.message, 'error'); }
    finally { polling = false; }
  }
  $('generateButton').addEventListener('click', async event => {
    if (!selected.length) { window.ArtifactAugment.toast('Choose at least one source image first.', 'error'); return; }
    if (!$('lightingToggle').checked && !$('geometryToggle').checked) { window.ArtifactAugment.toast('Enable lighting or viewing-angle transformations.', 'error'); return; }
    const button = event.currentTarget; button.disabled = true; button.querySelector('span:first-child').textContent = 'Submitting batch…';
    const data = new FormData(); selected.forEach(file => data.append('images', file));
    const gammaValue = Number($('gamma').value) / 100;
    const values = {category:$('categoryInput').value, lighting:$('lightingToggle').checked, geometry:$('geometryToggle').checked,
      brightness:Number($('brightness').value)/100, contrast:Number($('contrast').value)/100,
      gamma_min:0.55 + gammaValue*.45, gamma_max:1.05 + gammaValue*.45,
      illumination:Number($('illumination').value)/100, rotation:Number($('rotation').value),
      perspective:Number($('perspective').value)/100, flip_probability:$('flipToggle').checked ? .25 : 0,
      vertical_flip_probability:$('verticalFlipToggle').checked ? .25 : 0,
      probability:Number($('probability').value)/100, variations:$('variationCount').value, seed:$('seedInput').value || 42};
    Object.entries(values).forEach(([key,value]) => data.append(key, value));
    try {
      const response = await fetch('/api/jobs', {method:'POST', body:data}); const result = await response.json();
      if (!response.ok) throw new Error(result.error || 'The processing job could not be started.');
      $('resultsPanel').hidden = true; $('jobProgress').hidden = false; $('progressFill').style.width = '0%';
      window.ArtifactAugment.toast('Batch accepted. Monitoring backend processing.', 'success');
      pollJob(result.job_id);
    } catch (error) { window.ArtifactAugment.toast(error.message, 'error'); }
    finally { button.disabled = false; button.querySelector('span:first-child').textContent = 'Generate variations'; }
  });
})();
