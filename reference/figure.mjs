// Render the two opponent comparisons from the aggregate results. No dependencies.
import { readFileSync, writeFileSync } from 'node:fs';
import assert from 'node:assert/strict';
const baseline = new URL('../results/baseline.json', import.meta.url);
const { results, seeds, rounds } = JSON.parse(readFileSync(baseline, 'utf8'));
const blue = '#65d6f5', orange = '#ffaf77';
const svg = [`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 474" width="1120" height="474" role="img" aria-labelledby="title desc">
<title id="title">Joint rejection by sharing rule and supplier</title>
<desc id="desc">Frozen buyer pairs face the supplier from training or suppliers from other runs. Each point summarizes ${seeds} independent training runs of ${rounds} episodes per condition.</desc>
<rect width="1120" height="474" rx="15" fill="#10192a"/>
<g font-family="DejaVu Sans,Arial,sans-serif" fill="#eef5ff">`];
function text(x, y, label, size=17, anchor='start', color='#b9cbe1', weight=400) {
  svg.push(`<text x="${x}" y="${y}" font-size="${size}" text-anchor="${anchor}" fill="${color}" font-weight="${weight}">${label}</text>`);
}
function line(x1,y1,x2,y2,color='#304259',width=1) {
  svg.push(`<path d="M${x1} ${y1} L${x2} ${y2}" stroke="${color}" stroke-width="${width}"/>`);
}
function marker(x,y,key,color) {
  svg.push(key==='swapped' ? `<circle cx="${x}" cy="${y}" r="5" fill="${color}"/>`
    : `<rect x="${x-4.5}" y="${y-4.5}" width="9" height="9" fill="${color}"/>`);
}
text(35,44,'Both buyers reject the offers',25,'start','#f2f7ff',700);
for (const [key,color,left,label] of [['swapped',blue,511,'Supplier from another run'],['own',orange,852,'Original supplier']]) {
  line(left,37,left+32,37,color,3);
  marker(left+16,37,key,color);
  text(left+45,43,label,18,'start','#e1edf9');
}
for (const [index,pact] of ['required','optional'].entries()) {
  const rows = results.filter(r => r.pact===pact).sort((a,b)=>a.sharePercent-b.sharePercent);
  assert.deepEqual(rows.map(r=>r.sharePercent), Array.from({length:11},(_,i)=>5*i));
  const x = p => 85+index*535+7.7*p;
  const y = pct => +(365-2.38*pct).toFixed(2);
  text(x(0),98,index?'Voluntary sharing':'Required sharing',21,'start','#eef5ff',700);
  for(const p of [0,25,50,75,100]) {
    line(x(0),y(p),x(50),y(p));
    text(x(0)-13,y(p)+6,p+'%',16,'end');
  }
  for(const p of [0,10,20,30,40,50]) text(x(p),399,p+'%',16,'middle');
  for (const [key,color] of [['swapped',blue],['own',orange]]) {
    const points = rows.map(row=>[x(row.sharePercent),y(row.rejectionPercent[key])]);
    svg.push(`<polyline points="${points.join(' ')}" stroke="${color}" stroke-width="3.5" stroke-linejoin="round" fill="none"/>`);
    for(const [px,py] of points) marker(px,py,key,color);
    text(x(50)+12,points.at(-1)[1]+6,rows.at(-1).rejectionPercent[key].toFixed(1)+'%',17,'start',color,700);
  }
}
text(560,449,'Share of each accepted payment transferred to the other buyer',18,'middle','#e0ebf8');
svg.push('</g></svg>');
writeFileSync(new URL('../results/rejection.svg',import.meta.url),svg.join('\n')+'\n');
