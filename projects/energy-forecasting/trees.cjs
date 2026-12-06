// Deterministic histogram trees used in the original experiment.
const fs = require('node:fs');
const { performance } = require('node:perf_hooks');
const y = JSON.parse(fs.readFileSync(0, 'utf8'));
const trainEnd = 6120;
const inputs = Array.from({ length: 24 }, (_, i) => i + 1);
const train = Array.from({ length: trainEnd - 168 }, (_, i) => i + 168);

function forecast(tree, index, featureValue) {
  while (typeof tree !== 'number') {
    tree = featureValue(index, tree.feature) < tree.threshold ? tree.left : tree.right;
  }
  return tree;
}

function forest(seed, weekly = true) {
  const features = weekly ? [...inputs, 168] : inputs;
  function random() {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  function grow(rows, depth) {
    const n = rows.length;
    const total = rows.reduce((sum, i) => sum + y[i], 0);
    if (depth === 12 || n < 10) return total / n;
    const candidates = [...features];
    let best = -1, feature, threshold;
    for (let j = 0; j < 6; j++) {
      const k = j + Math.floor(random() * (candidates.length - j));
      [candidates[j], candidates[k]] = [candidates[k], candidates[j]];
      const lag = candidates[j];
      let low = Infinity, high = -Infinity;
      for (const i of rows) {
        low = Math.min(low, y[i-lag]);
        high = Math.max(high, y[i-lag]);
      }
      if (high <= low) continue;
      const counts = new Int32Array(32), sums = new Float64Array(32);
      const scale = 32 / (high-low);
      for (const i of rows) {
        const bin = Math.min(31, Math.floor((y[i-lag]-low)*scale));
        counts[bin]++;
        sums[bin] += y[i];
      }
      let count = 0, sum = 0;
      for (let b = 0; b < 31; b++) {
        count += counts[b];
        sum += sums[b];
        const right = n-count;
        if (!counts[b] || count < 5 || right < 5) continue;
        const gain = count*right/n * (sum/count-(total-sum)/right)**2;
        if (gain > best) {
          best = gain;
          feature = lag;
          threshold = low + (b+1)/scale;
        }
      }
    }
    if (!(best > 0)) return total/n;
    const left = [], right = [];
    for (const i of rows) (y[i-feature] < threshold ? left : right).push(i);
    if (left.length < 5 || right.length < 5) return total/n;
    return {feature, threshold, left:grow(left,depth+1), right:grow(right,depth+1)};
  }
  const trees = Array.from({length:40}, () => grow(
    Array.from({length:train.length}, () => train[Math.floor(random()*train.length)]), 0));
  return y.slice(trainEnd).map((_, j) => trees.reduce((sum, tree) =>
    sum + forecast(tree, trainEnd+j, (i,lag) => y[i-lag]), 0)/trees.length);
}

function boosting(inputs = Array.from({ length: 24 }, (_, i) => i + 1)) {
  const bins = inputs.map(lag => {
    const sorted = train.map(i => y[i-lag]).sort((a,b) => a-b);
    const cuts = Array.from({length:63}, (_,i) => sorted[Math.floor((i+1)*sorted.length/64)]);
    return y.map((_,i) => {
      let b = 0;
      while (b < 63 && y[i-lag] > cuts[b]) b++;
      return b;
    });
  });
  const mean = train.reduce((sum,i) => sum+y[i],0)/train.length;
  const pred = y.map(() => mean);
  function grow(rows,depth) {
    const n = rows.length;
    const gradient = rows.reduce((sum,i) => sum+y[i]-pred[i],0);
    const leaf = gradient/(n+1);
    if (depth === 4 || n < 10) return leaf;
    let best = 0, feature, threshold;
    for (let f=0; f<inputs.length; f++) {
      const counts=new Int32Array(64), sums=new Float64Array(64);
      for (const i of rows) {
        const b=bins[f][i];
        counts[b]++;
        sums[b]+=y[i]-pred[i];
      }
      let count=0, sum=0;
      for (let b=0; b<63; b++) {
        count+=counts[b];
        sum+=sums[b];
        if (!counts[b] || count<5 || n-count<5) continue;
        const gain=sum*sum/(count+1)+(gradient-sum)**2/(n-count+1)-gradient*gradient/(n+1);
        if (gain>best) {
          best=gain;
          feature=f;
          threshold=b+1;
        }
      }
    }
    if (!best) return leaf;
    const left=[],right=[];
    for (const i of rows) (bins[feature][i]<threshold ? left:right).push(i);
    return {feature,threshold,left:grow(left,depth+1),right:grow(right,depth+1)};
  }
  for (let round=0; round<160; round++) {
    const tree=grow(train,0);
    for (let i=168; i<y.length; i++) pred[i]+=0.05*forecast(tree,i,(index,f)=>bins[f][index]);
  }
  return pred.slice(trainEnd);
}
const results = [];
function measure(model, seed, run) {
  const start = performance.now();
  const predictions = run();
  results.push({model, seed, predictions, seconds:(performance.now()-start)/1000});
}
const alternative = process.argv.includes('--alternative');
measure('Boost',0,()=>boosting(alternative ? [...inputs,168] : inputs));
for (const seed of [11,22,33,44,55]) measure('RF',seed,()=>forest(seed,!alternative));
process.stdout.write(JSON.stringify(results));
