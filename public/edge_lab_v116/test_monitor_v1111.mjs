import assert from 'node:assert/strict';
import {test} from 'node:test';
import {readFileSync} from 'node:fs';
import {DatabaseSync} from 'node:sqlite';
import {handleMonitor,expectedMonitorEvent} from './monitor_v1111.mjs';
import worker from './worker.mjs';

const TOKEN='V1111_BRIDGE_TOKEN_LONG_ENOUGH_FAKE_CLEARED_0123456789';
const TENANT='a'.repeat(64);
const BASE='https://lab.invalid/_lab/monitor/';
const schema=readFileSync(new URL('./schema_monitor_v1111.sql',import.meta.url),'utf8');
class SQLiteD1 {
  constructor(){this.db=new DatabaseSync(':memory:');this.db.exec('PRAGMA foreign_keys=ON');this.db.exec(schema);this.count=0;}
  prepare(sql){return {bind:(...args)=>({
    run:async()=>{this.count++;const r=this.db.prepare(sql).run(...args);return {success:true,meta:{changes:Number(r.changes)}};},
    first:async()=>this.db.prepare(sql).get(...args)??null,
    all:async()=>({success:true,results:this.db.prepare(sql).all(...args)}),
  })};}
  async batch(stmts){this.db.exec('BEGIN IMMEDIATE');try{const results=[];for(const s of stmts)results.push(await s.run());this.db.exec('COMMIT');return results;}catch(e){this.db.exec('ROLLBACK');throw e;}}
  countRows(table){return Number(this.db.prepare(`SELECT COUNT(*) AS n FROM ${table}`).get().n);}
  close(){this.db.close();}
}
const env=()=>({LAB_SYNTHETIC_ONLY:'1',BRIDGE_TOKEN:TOKEN,
  LAB_TOKEN:'EXISTING_LAB_TOKEN_FAKE_1234567890ABCDEFGHIJKLMNOP',LAB_DB:new SQLiteD1()});
const event=async(t=TENANT)=>expectedMonitorEvent(TOKEN,t);
const data=async(t=TENANT)=>({kind:'SYNTHETIC_MONITOR',recipient_key:t,event_id:await event(t)});
async function req(action,body=null,token=TOKEN){return new Request(BASE+action,{method:'POST',
  headers:{'content-type':'application/json','x-bridge-token':token},body:JSON.stringify(body??await data())});}
const call=async(e,action,body)=>{const response=await handleMonitor(await req(action,body),e);return [response.status,await response.json()];};

test('public static status: config only; no D1 query',async()=>{
  const e=env();try{const r=await handleMonitor(new Request(BASE+'status'),e);const j=await r.json();
    assert.equal(j.version,'1.1.11');assert.equal(j.monitor_enabled,true);
    assert.equal(j.automatic_retry_enabled,false);assert.equal(j.real_garmin_push_enabled,false);
    assert.equal(e.LAB_DB.count,0);assert.doesNotMatch(JSON.stringify(j),/TOKEN|recipient_key/);
  }finally{e.LAB_DB.close();}
});
test('inspect missing is explicit 404 without creating any row',async()=>{
  const e=env();try{const [status,j]=await call(e,'inspect');assert.equal(status,404);
    assert.equal(j.status,'SYNTHETIC_EVENT_NOT_FOUND');assert.equal(e.LAB_DB.countRows('lab_monitor_v1111'),0);
  }finally{e.LAB_DB.close();}
});
test('seed is idempotent; inspect only performs reads',async()=>{
  const e=env();try{
    assert.equal((await call(e,'seed'))[1].status,'PENDING_SYNTHETIC');
    assert.equal((await call(e,'seed'))[1].attempts,0);
    const before=e.LAB_DB.count;
    const [status,j]=await call(e,'inspect');
    assert.equal(status,200);assert.equal(j.acknowledged,false);assert.equal(j.remaining_attempts,4);
    assert.deepEqual(j.history,[{attempt:0,action:'SEED',code:'NONE'}]);
    assert.equal(e.LAB_DB.count,before);assert.equal(e.LAB_DB.countRows('lab_monitor_history_v1111'),1);
    assert.equal(Object.hasOwn(j,'created_at'),false);
  }finally{e.LAB_DB.close();}
});
test('D1 conditional UPDATE enforces FOUR claims even after attempts to bypass it',async()=>{
  const e=env();try{
    await call(e,'seed');
    for(let i=1;i<=4;i++){
      const [status,j]=await call(e,'claim');
      assert.equal(status,200);assert.equal(j.attempts,i);
      assert.equal(j.remaining_attempts,4-i);
    }
    for(let i=0;i<8;i++){
      const [status,j]=await call(e,'claim');
      assert.equal(status,200);assert.equal(j.status,'ATTEMPT_LIMIT_REACHED');
      assert.equal(j.attempts,4);assert.equal(j.claim_accepted,false);
    }
    assert.equal(e.LAB_DB.countRows('lab_monitor_history_v1111'),5);
  }finally{e.LAB_DB.close();}
});
test('bounded error-code journal and ACK after claim, with replay-safe mutations',async()=>{
  const e=env();try{
    await call(e,'seed');
    assert.equal((await call(e,'ack'))[1].status,'CLAIM_REQUIRED');
    await call(e,'claim');
    const failure={...await data(),failure_code:'SIMULATED_NEON_UNAVAILABLE'};
    let j=(await call(e,'fail',failure))[1];
    assert.equal(j.last_failure_code,'SIMULATED_NEON_UNAVAILABLE');
    assert.equal(j.history[0].code,'SIMULATED_NEON_UNAVAILABLE');
    j=(await call(e,'fail',{...failure,failure_code:'SIMULATED_D1_ACK_UNAVAILABLE'}))[1];
    // At most one failure for each claim; second call cannot falsify history.
    assert.equal(j.last_failure_code,'SIMULATED_NEON_UNAVAILABLE');
    j=(await call(e,'ack'))[1];
    assert.equal(j.status,'ACKED_SYNTHETIC');assert.equal(j.acknowledged,true);
    assert.equal(j.history[0].action,'ACK');
    const count=e.LAB_DB.countRows('lab_monitor_history_v1111');
    assert.equal((await call(e,'claim'))[1].attempts,1);
    assert.equal((await call(e,'ack'))[1].attempts,1);
    assert.equal(e.LAB_DB.countRows('lab_monitor_history_v1111'),count);
  }finally{e.LAB_DB.close();}
});
test('two independently HMAC-bound recipients never share a record',async()=>{
  const e=env();try{
    const A=await data(),B=await data('b'.repeat(64));
    assert.notEqual(A.event_id,B.event_id);
    assert.equal((await call(e,'seed',A))[0],200);
    assert.equal((await call(e,'seed',B))[0],200);
    await call(e,'claim',A);await call(e,'claim',B);
    assert.equal((await call(e,'inspect',A))[1].attempts,1);
    assert.equal((await call(e,'inspect',B))[1].attempts,1);
    assert.equal(e.LAB_DB.countRows('lab_monitor_v1111'),2);
  }finally{e.LAB_DB.close();}
});
test('invalid token, forged event, real Garmin payload and invalid failure are rejected before D1',async()=>{
  const e=env();try{
    const a=await data();
    assert.equal((await handleMonitor(await req('seed',a,'WRONG_TOKEN_SHOULD_NEVER_PASS_0123456789012345'),e)).status,401);
    assert.equal((await call(e,'seed',{...a,event_id:'SYNTHETIC_MONITOR_V1111_'+('0'.repeat(32))}))[0],403);
    assert.equal((await call(e,'seed',{...a,userId:'REAL_GARMIN_ID'}))[0],422);
    assert.equal((await call(e,'fail',{...a,failure_code:'REAL_DATABASE_PASSWORD'}))[0],422);
    assert.equal(e.LAB_DB.countRows('lab_monitor_v1111'),0);
  }finally{e.LAB_DB.close();}
});
test('after four failed attempts, no more claims; history stays bounded and ACK can mark committed row',async()=>{
  const e=env();try{await call(e,'seed');
    for(let i=0;i<4;i++){
      await call(e,'claim');
      await call(e,'fail',{...await data(),failure_code:'SIMULATED_NEON_UNAVAILABLE'});
    }
    const j=(await call(e,'inspect'))[1];
    assert.equal(j.status,'ATTEMPT_LIMIT_REACHED');assert.equal(j.history.length,6);
    assert.equal(e.LAB_DB.countRows('lab_monitor_history_v1111'),9);
    await call(e,'ack'); // Only a trusted caller who has independently committed to Neon may send this.
    assert.equal((await call(e,'inspect'))[1].status,'ACKED_SYNTHETIC');
    assert.equal(e.LAB_DB.countRows('lab_monitor_history_v1111'),10);
  }finally{e.LAB_DB.close();}
});
test('old routes survive new router and monitor disabled fails closed',async()=>{
  const e=env();try{
    const [status,j]=await call(e,'seed');assert.equal(status,200);
    const response=await worker.fetch(new Request(BASE+'status'),e);
    assert.equal((await response.json()).version,'1.1.11');
    assert.equal((await (await worker.fetch(new Request('https://lab.invalid/_lab/recovery/status'),e)).json()).version,'1.1.8');
    assert.equal((await (await worker.fetch(new Request('https://lab.invalid/_lab/bridge/status'),e)).json()).version,'1.1.7');
    e.LAB_SYNTHETIC_ONLY='0';
    assert.equal((await call(e,'inspect'))[0],503);
    assert.equal((await handleMonitor(new Request(BASE+'status'),e)).status,200);
    assert.equal(j.mode,'SYNTHETIC_MONITOR_ONLY');
  }finally{e.LAB_DB.close();}
});
