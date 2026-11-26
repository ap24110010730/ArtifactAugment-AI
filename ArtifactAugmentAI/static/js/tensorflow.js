(() => {
  const $=id=>document.getElementById(id); if(!$('prepareTf')) return;
  const escape=window.ArtifactAugment.escape;
  async function loadStatus() {
    try {
      const response=await fetch('/api/tensorflow/status'), status=await response.json();
      $('tfBadge').textContent=status.available?`INSTALLED · TENSORFLOW ${status.version}`:(status.dependency_error?.includes("No module named")?'NOT INSTALLED':'FAILED TO LOAD');
      $('tfBadge').style.color=status.available?'#a8e4c9':'#f1c879'; $('tfBadge').style.borderColor=status.available?'rgba(52,211,153,.2)':'rgba(251,191,36,.2)';
      $('dependencyState').innerHTML=status.available?`<span class="health-ring">✓</span> INSTALLED · TensorFlow ${escape(status.version)}`:`<span style="color:#fbbf24">●</span> ${escape(status.dependency_error?.includes("No module named")?'NOT INSTALLED':'FAILED TO LOAD')}`;
      const sparse=status.identity_count<3;
      $('tfDataSummary').textContent=`${status.original_count} original artifacts · ${status.augmented_count} augmented images · ${status.identity_count} source identities · ${status.categories.length} categories.${sparse?' WARNING: fewer than three identities; an independent three-way split cannot be filled.':''} ${status.dependency_error||''}`;
      $('tfDataSummary').classList.toggle('tf-data-warning',sparse);
      $('prepareTf').textContent=status.image_count?`Prepare dataset · ${status.image_count} images`:'Prepare dataset';
      $('prepareTf').disabled=!status.image_count;
    } catch(error) { $('dependencyState').textContent=error.message; }
  }
  $('prepareTf').addEventListener('click',async event=>{
    const button=event.currentTarget, initial=button.innerHTML; button.disabled=true; button.innerHTML='<span class="spinner"></span> Preparing…'; $('tfResult').hidden=true;
    try {
      const train=Number($('tfTrain').value), validation=Number($('tfValidation').value), test=Number($('tfTest').value);
      if([train,validation,test].some(value=>!Number.isFinite(value)||value<0||value>100)||train+validation+test!==100) throw new Error('Train, validation and test shares must be whole percentages that add up to 100.');
      const settings={train:train/100,validation:validation/100,test:test/100,seed:Number($('tfSeed').value),image_size:Number($('tfImageSize').value),batch_size:Number($('tfBatchSize').value)};
      if(!Number.isInteger(settings.seed)||settings.seed<0||settings.seed>4294967295) throw new Error('Random seed must be from 0 to 4,294,967,295.');
      if(!Number.isInteger(settings.image_size)||settings.image_size<32||settings.image_size>2048) throw new Error('Image size must be from 32 to 2,048 pixels.');
      if(!Number.isInteger(settings.batch_size)||settings.batch_size<1||settings.batch_size>512) throw new Error('Batch size must be from 1 to 512.');
      const response=await fetch('/api/tensorflow/prepare',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(settings)});
      const data=await response.json(); if(!response.ok) throw new Error(data.error||'Could not prepare the dataset.');
      ['train','validation','test'].forEach((key,index)=>$('splitVisual').querySelectorAll('strong')[index].textContent=data.counts[key]??0);
      $('tfResult').hidden=false;
      const pipeline=data.tf_data_initialized?`<span class="tf-state-chip ready">READY</span> <strong>TensorFlow ${escape(data.tensorflow_version)} initialized.</strong> ${escape(JSON.stringify(data.batches))} batches read; sample tensor <code>${escape(JSON.stringify(data.sample_batches))}</code>. Pixel values are normalized from 0 to 1.`:`<span class="tf-state-chip failed">FAILED</span> <strong>tf.data initialization failed.</strong> ${escape(data.initialization_error||data.dependency_error||'TensorFlow could not be loaded.')}`;
      const warnings=(data.warnings||[]).map(warning=>`<li>${escape(warning)}</li>`).join('');
      const warningChip=warnings?'<span class="tf-state-chip warning">WARNING</span> ':'';
      const download=data.manifest_download_url?`<a class="button button-small button-quiet tf-download" href="${escape(data.manifest_download_url)}">Download split manifest ↓</a>`:'';
      $('tfResult').innerHTML=`${warningChip}${pipeline}<br>Split run <code>${escape(data.run_id)}</code> · ${escape(JSON.stringify(data.identity_counts))} source identities · leakage-free: <strong>${data.leakage_free?'yes':'no'}</strong><br>Image size ${data.image_size[0]} × ${data.image_size[1]} px · batch size ${data.batch_size} · seed ${data.seed}<br>Category counts: <code>${escape(JSON.stringify(data.category_counts))}</code>${warnings?`<ul class="tf-warnings">${warnings}</ul>`:''}<div class="tf-result-actions">${download}</div>`;
      if(data.tf_data_initialized) window.ArtifactAugment.toast('Grouped split created and tf.data batches verified.','success'); else window.ArtifactAugment.toast('Split created, but tf.data could not initialize.','error');
    } catch(error) { $('tfResult').hidden=false; $('tfResult').textContent=error.message; window.ArtifactAugment.toast(error.message,'error'); }
    finally { button.disabled=false; button.innerHTML=initial; loadStatus(); }
  });
  loadStatus();
})();
