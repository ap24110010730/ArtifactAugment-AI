(() => {
  const $ = id => document.getElementById(id);
  const grid = $('datasetGrid'); if (!grid) return;
  const escape = window.ArtifactAugment.escape;
  let kind = 'all', view = 'grid', items = [], total = 0, timer;
  const query = () => {
    const params = new URLSearchParams(); params.set('kind', kind);
    if ($('categoryFilter').value !== 'all') params.set('category', $('categoryFilter').value);
    if ($('transformFilter').value) params.set('transformation', $('transformFilter').value);
    if ($('datasetSearch').value.trim()) params.set('search', $('datasetSearch').value.trim());
    return params.toString();
  };
  function render() {
    $('datasetCount').textContent = new Intl.NumberFormat().format(total);
    $('datasetCountNote').textContent = `${items.length} shown in current view`;
    if (!items.length) {
      grid.innerHTML = '';
      if (total === 0) $('datasetEmpty').hidden = false;
      else { $('datasetEmpty').hidden = true; grid.innerHTML = '<div class="job-empty">No images match these filters.</div>'; }
      return;
    }
    $('datasetEmpty').hidden = true;
    grid.classList.toggle('dataset-list', view === 'list');
    grid.innerHTML = items.map(record => {const identity=record.original_id||record.id, identityHtml=`<code class="source-id" title="${escape(identity)}">${escape(identity)}</code>`, lineage=record.kind==='original'?`Source identity · ${identityHtml}`:`${escape(record.transformation)} · source ${identityHtml}`;return `<article class="dataset-card" data-id="${escape(record.id)}" tabindex="0" role="button" aria-label="Inspect ${escape(record.filename)}"><div class="dataset-card-image"><img loading="lazy" src="${record.preview_url}" alt="${escape(record.category)} artifact, ${escape(record.kind)}"><span class="kind-tag ${record.kind}">${record.kind === 'original' ? 'ORIGINAL' : 'AUGMENTED'}</span></div><div class="dataset-card-info"><strong title="${escape(record.filename)}">${escape(record.filename)}</strong><small>${escape(record.category)} · ${record.width} × ${record.height} px</small><span><span>${lineage}</span><span>${new Date(record.created_at).toLocaleDateString()}</span></span></div></article>`}).join('');
    grid.querySelectorAll('.dataset-card').forEach(card => {
      card.addEventListener('click', () => showDetail(card.dataset.id));
      card.addEventListener('keydown', event => { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); showDetail(card.dataset.id); } });
    });
  }
  async function load() {
    grid.innerHTML = '<div class="loading-state"><span class="spinner"></span> Loading your local collection…</div>';
    try {
      const [datasetResponse, statsResponse] = await Promise.all([fetch(`/api/dataset?${query()}`),fetch('/api/stats')]);
      const data = await datasetResponse.json(), stats = await statsResponse.json();
      if (!datasetResponse.ok) throw new Error(data.error || 'Could not load dataset.');
      items = data.items; total = data.total;
      $('sourceCount').textContent = new Intl.NumberFormat().format(stats.original_artifacts);
      $('categoryCount').textContent = new Intl.NumberFormat().format(stats.artifact_categories);
      $('allCount').textContent = stats.original_artifacts + stats.augmented_variations;
      $('originalCount').textContent = stats.original_artifacts; $('augmentedCount').textContent = stats.augmented_variations;
      const selectedCategory = $('categoryFilter').value;
      $('categoryFilter').innerHTML = '<option value="all">All categories</option>' + data.categories.map(category => `<option value="${escape(category)}">${escape(category)}</option>`).join('');
      $('categoryFilter').value = data.categories.includes(selectedCategory) ? selectedCategory : 'all';
      const selectedTransform = $('transformFilter').value;
      $('transformFilter').innerHTML = '<option value="">All transformations</option>' + data.transformations.map(t => `<option value="${escape(t)}">${escape(t.replaceAll('_',' '))}</option>`).join('');
      $('transformFilter').value = data.transformations.includes(selectedTransform) ? selectedTransform : '';
      render();
    } catch (error) { grid.innerHTML = `<div class="job-empty">${escape(error.message)}</div>`; }
  }
  async function showDetail(id) {
    try {
      const response = await fetch(`/api/images/${encodeURIComponent(id)}`), record = await response.json();
      if (!response.ok) throw new Error(record.error || 'Could not load image metadata.');
      $('modalImage').src = record.preview_url; $('modalTitle').textContent = record.kind === 'original' ? 'Original artifact' : 'Augmented variation';
      const quality = record.quality || {}, metrics = quality.metrics || {};
      const rows = [['Filename',record.filename],['Original upload name',record.source_filename||record.filename],['Type',record.kind],['Category',record.category],['Dimensions',`${record.width} × ${record.height} px`],['File size',`${(record.size_bytes/1048576).toFixed(2)} MB`],['Transformation',record.transformation],['Parameters',JSON.stringify(record.parameters)],['Source artifact ID',record.original_id || record.id],['Generated',new Date(record.created_at).toLocaleString()],['Random seed',record.seed ?? '—'],['Luminance',metrics.mean_luminance ?? '—'],['Clipped pixels',metrics.clipped_pixels_percent == null ? '—' : `${metrics.clipped_pixels_percent}%`],['Sharpness indicator',metrics.sharpness_laplacian_variance ?? '—'],['Validation indicators',(quality.issues || []).join(' ') || 'No automated flags'],['Visual assessment','Human review required']];
      const compare=$('modalCompare'), image=$('modalImage'), slider=$('modalCompareSlider');
      const pairedVariation=record.kind==='augmented'?record:(record.variations||[])[0];
      const pairedSource=record.kind==='augmented'?record.original:record;
      if(pairedVariation&&pairedSource){image.hidden=true;compare.hidden=false;$('modalCompareOriginal').src=pairedSource.preview_url;$('modalCompareVariation').src=pairedVariation.preview_url;slider.value=50;$('modalCompareVariation').style.clipPath='inset(0 50% 0 0)';}
      else {image.hidden=false;compare.hidden=true;}
      $('modalMetadata').innerHTML = `<div class="metadata-list">${rows.map(([label,value]) => `<div class="${label==='Quality indicators'?'quality-row':''}"><span>${escape(label)}</span><strong>${escape(value)}</strong></div>`).join('')}</div>`;
      $('imageModal').hidden = false; document.body.style.overflow = 'hidden'; $('modalClose').focus();
    } catch (error) { window.ArtifactAugment.toast(error.message,'error'); }
  }
  document.querySelectorAll('#kindFilters button').forEach(button => button.addEventListener('click', () => {
    document.querySelector('#kindFilters .active')?.classList.remove('active'); button.classList.add('active'); kind=button.dataset.kind; load();
  }));
  $('categoryFilter').addEventListener('change', load); $('transformFilter').addEventListener('change', load);
  $('datasetSearch').addEventListener('input', () => { clearTimeout(timer); timer=setTimeout(load,220); });
  document.querySelectorAll('.view-switch button').forEach(button => button.addEventListener('click', () => {
    document.querySelector('.view-switch .active')?.classList.remove('active'); button.classList.add('active'); view=button.dataset.view; render();
  }));
  $('modalClose').addEventListener('click', () => { $('imageModal').hidden=true; document.body.style.overflow=''; });
  $('modalCompareSlider').addEventListener('input', event => { $('modalCompareVariation').style.clipPath=`inset(0 ${100-Number(event.target.value)}% 0 0)`; });
  $('imageModal').addEventListener('click', event => { if (event.target === $('imageModal')) { $('imageModal').hidden=true; document.body.style.overflow=''; } });
  document.addEventListener('keydown', event => { if (event.key === 'Escape' && !$('imageModal').hidden) { $('imageModal').hidden=true; document.body.style.overflow=''; } });
  load();
})();
