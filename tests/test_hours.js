const assert=require('node:assert/strict'); const fs=require('fs');const vm=require('vm');
const source=fs.readFileSync('frontend/js/core.js','utf8');
const context=vm.createContext({Intl,Date});vm.runInContext(source.slice(source.indexOf('function hoursStatus'),source.indexOf('function isSiteUpload')),context);
const hours={mon:'22:00-02:00',tue:'closed',wed:'09:00-18:00',thu:'closed',fri:'closed',sat:'closed',sun:'closed'};
const status=(time)=>context.hoursStatus(hours,new Date(time));
assert.match(status('2026-11-30T20:00:00Z'),/açık/); // Monday 23:00 Istanbul
assert.match(status('2026-11-30T22:00:00Z'),/açık/); // Tuesday 01:00
assert.match(status('2026-11-30T23:00:00Z'),/kapalı/); // exact closing time
hours.tue='';assert.match(status('2026-12-01T10:00:00Z'),/doğrulanamadı/);
hours.tue='closed';
assert.match(status('2026-11-30T20:00:00Z'),/yarın 02:00/);
assert.match(status('2026-11-30T22:00:00Z'),/02:00/);
assert.match(status('2026-12-02T08:00:00Z'),/18:00/);
assert.match(status('2026-12-02T15:00:00Z'),/kapalı/);
console.log('8 opening-hours assertions passed');
