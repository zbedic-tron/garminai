/** v1.1.11: bounded, HMAC-scoped, SYNTHETIC-only delivery monitor lab.
 * Existing Cloudflare D1; no Garmin sender authentication, no real payloads.
 * The Worker NEVER calls Neon/Render. Only authenticated MCP initiates writes.
 * D1 atomic UPDATE enforces a hard cap of four claims; journal records code-only
 * milestones, not activity/personal data. No scheduler or background retries.
 */
const HDR={'content-type':'application/json; charset=utf-8','cache-control':'no-store','x-content-type-options':'nosniff'};
const PREFIX='SYNTHETIC_MONITOR_V1111_';
const MODE='SYNTHETIC_MONITOR_ONLY';
const MAX=4;
const KEY_RE=/^[0-9a-f]{64}$/;
const EVENT_RE=/^SYNTHETIC_MONITOR_V1111_[0-9a-f]{32}$/;
const FAIL_CODES=new Set(['SIMULATED_NEON_UNAVAILABLE','SIMULATED_D1_ACK_UNAVAILABLE']);
const enc=new TextEncoder();
const send=(status,code,extra={})=>new Response(JSON.stringify({status:code,mode:MODE,...extra}),{status,headers:HDR});
async function sha(data){return [...new Uint8Array(await crypto.subtle.digest('SHA-256',enc.encode(data)))].map(n=>n.toString(16).padStart(2,'0')).join('');}
async function hmacHex(secret,msg){const key=await crypto.subtle.importKey('raw',enc.encode(secret),{name:'HMAC',hash:'SHA-256'},false,['sign']);return [...new Uint8Array(await crypto.subtle.sign('HMAC',key,enc.encode(msg)))].map(n=>n.toString(16).padStart(2,'0')).join('');}
async function matches(a,b){if(typeof a!=='string'||typeof b!=='string'||a.length<40||b.length<40||a.length>4096)return false;const [x,y]=await Promise.all([sha(a),sha(b)]);let d=0;for(let i=0;i<x.length;i++)d|=x.charCodeAt(i)^y.charCodeAt(i);return d===0;}
export async function expectedMonitorEvent(secret,tenant){return PREFIX+(await hmacHex(secret,'garminai-v1111-monitor-event\x00'+tenant)).slice(0,32);}
async function bodyFor(request,action){
  if(request.headers.get('content-type')?.split(';',1)[0].trim().toLowerCase()!=='application/json')return null;
  const length=request.headers.get('content-length');if(length&&(!/^\d+$/.test(length)||Number(length)>1024))return null;
  const raw=await request.arrayBuffer();if(!raw.byteLength||raw.byteLength>1024)return null;
  const data=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(raw));
  if(!data||typeof data!=='object'||Array.isArray(data))return null;
  if(Object.keys(data).sort().join(',')!==(action==='fail'?'event_id,failure_code,kind,recipient_key':'event_id,kind,recipient_key'))return null;
  if(data.kind!=='SYNTHETIC_MONITOR'||typeof data.recipient_key!=='string'||!KEY_RE.test(data.recipient_key)||
     typeof data.event_id!=='string'||!EVENT_RE.test(data.event_id))return null;
  if(action==='fail'&&!FAIL_CODES.has(data.failure_code))return null;
  return data;
}
const validDbSuccess=r=>r&&r.success===true;
async function executeBatch(db,stmts){
  const results=await db.batch(stmts);
  if(!Array.isArray(results)||results.length!==stmts.length||!results.every(validDbSuccess))throw Error('D1_BATCH_NOT_DURABLE');
  return results;
}
async function state(db,tenant,event){
  const row=await db.prepare(`SELECT payload_digest,attempt_count,last_failure_code,acked_at,
      MAX(0,CAST(strftime('%s','now') AS INTEGER)-CAST(strftime('%s',created_at) AS INTEGER)) AS age_seconds
      FROM lab_monitor_v1111 WHERE recipient_key=? AND event_id=?`).bind(tenant,event).first();
  if(!row)return null;
  if(typeof row.payload_digest!=='string'||!KEY_RE.test(row.payload_digest)||
     typeNumberInvalid(row.attempt_count)||row.attempt_count>MAX||
     !['NONE',...FAIL_CODES].includes(row.last_failure_code)||
     typeNumberInvalid(row.age_seconds)||row.age_seconds>1e10)throw Error('D1_INVALID_MONITOR');
  const rows=await db.prepare(`SELECT attempt_no,action,failure_code FROM lab_monitor_history_v1111
      WHERE recipient_key=? AND event_id=? ORDER BY id DESC LIMIT 6`).bind(tenant,event).all();
  if(!rows||rows.success!==true||!Array.isArray(rows.results)||rows.results.length>6)throw Error('D1_INVALID_JOURNAL');
  const history=rows.results.map(r=>{
    if(typeNumberInvalid(r.attempt_no)||r.attempt_no>MAX||!['SEED','CLAIM','FAIL','ACK'].includes(r.action)||
       !['NONE',...FAIL_CODES].includes(r.failure_code)||
       ((r.action==='FAIL')!==FAIL_CODES.has(r.failure_code)))throw Error('D1_INVALID_LOG_ROW');
    return {attempt:r.attempt_no,action:r.action,code:r.failure_code};
  });
  const acked=typeof row.acked_at==='string'&&row.acked_at.length>0;
  return {digest:row.payload_digest,acknowledged:acked,attempts:row.attempt_count,
    remaining:MAX-row.attempt_count,last_failure_code:row.last_failure_code,
    age_bucket:row.age_seconds>=86400?'OVER_24H':row.age_seconds>=1800?'30M_TO_24H':'UNDER_30M',
    history};
}
function typeNumberInvalid(v){return !Number.isSafeInteger(v)||v<0;}
export async function handleMonitor(request,env){
  let url;try{url=new URL(request.url);}catch{return send(400,'INVALID_URL');}
  if(url.pathname==='/_lab/monitor/status'&&request.method==='GET'&&!url.search){
    return send(200,'MONITOR_LAB_STATUS',{version:'1.1.11',monitor_enabled:env?.LAB_SYNTHETIC_ONLY==='1'&&!!env?.LAB_DB&&
      typeof env?.BRIDGE_TOKEN==='string'&&env.BRIDGE_TOKEN.length>=40,
      d1_atomic_claim_limit:MAX,code_only_journal:true,real_garmin_push_enabled:false,
      outbounds_to_neon_or_render:false,automatic_retry_enabled:false,synthetic_only:true});
  }
  const m=/^\/_lab\/monitor\/(seed|claim|fail|ack|inspect)$/.exec(url.pathname);
  if(!m||request.method!=='POST'||url.search)return send(404,'NOT_FOUND');
  if(env?.LAB_SYNTHETIC_ONLY!=='1'||!env?.LAB_DB||typeof env?.BRIDGE_TOKEN!=='string'||env.BRIDGE_TOKEN.length<40)return send(503,'LAB_DISABLED');
  if(!(await matches(request.headers.get('x-bridge-token'),env.BRIDGE_TOKEN)))return send(401,'BRIDGE_AUTH_REQUIRED');
  let body;try{body=await bodyFor(request,m[1]);}catch{return send(400,'INVALID_JSON');}
  if(!body)return send(422,'SYNTHETIC_ONLY');
  if(body.event_id!==await expectedMonitorEvent(env.BRIDGE_TOKEN,body.recipient_key))return send(403,'RECIPIENT_BINDING_INVALID');
  const db=env.LAB_DB,tenant=body.recipient_key,event=body.event_id;
  const digest=await sha(tenant+'\x00'+event+'\x00SYNTHETIC_MONITOR');
  const action=m[1];
  let claimAccepted=null;
  try{
    if(action==='seed'){
      await executeBatch(db,[
        db.prepare(`INSERT INTO lab_monitor_v1111(recipient_key,event_id,payload_digest)
          VALUES (?,?,?) ON CONFLICT(recipient_key,event_id) DO NOTHING`).bind(tenant,event,digest),
        db.prepare(`INSERT INTO lab_monitor_history_v1111(recipient_key,event_id,attempt_no,action)
          SELECT recipient_key,event_id,0,'SEED' FROM lab_monitor_v1111
          WHERE recipient_key=? AND event_id=? AND payload_digest=?
          ON CONFLICT(recipient_key,event_id,attempt_no,action) DO NOTHING`).bind(tenant,event,digest)
      ]);
    }
    if(action==='claim'){
      const outcomes=await executeBatch(db,[
        // THIS single SQL update is the atomic attempt limit even with concurrent calls.
        db.prepare(`UPDATE lab_monitor_v1111 SET attempt_count=attempt_count+1,updated_at=CURRENT_TIMESTAMP
          WHERE recipient_key=? AND event_id=? AND payload_digest=? AND acked_at IS NULL AND attempt_count<4`).bind(tenant,event,digest),
        db.prepare(`INSERT INTO lab_monitor_history_v1111(recipient_key,event_id,attempt_no,action)
          SELECT recipient_key,event_id,attempt_count,'CLAIM' FROM lab_monitor_v1111
          WHERE recipient_key=? AND event_id=? AND payload_digest=? AND acked_at IS NULL AND attempt_count BETWEEN 1 AND 4
          ON CONFLICT(recipient_key,event_id,attempt_no,action) DO NOTHING`).bind(tenant,event,digest)
      ]);
      const changes=outcomes[0]?.meta?.changes;
      if(!Number.isSafeInteger(changes)||changes<0||changes>1)throw Error('D1_INVALID_CHANGES');
      claimAccepted=changes===1;
    }
    if(action==='fail'){
      await executeBatch(db,[
        db.prepare(`UPDATE lab_monitor_v1111 SET last_failure_code=?,updated_at=CURRENT_TIMESTAMP
          WHERE recipient_key=? AND event_id=? AND payload_digest=? AND acked_at IS NULL AND attempt_count BETWEEN 1 AND 4
          AND NOT EXISTS(SELECT 1 FROM lab_monitor_history_v1111 h WHERE
            h.recipient_key=? AND h.event_id=? AND h.attempt_no=lab_monitor_v1111.attempt_count AND h.action='FAIL')`)
          .bind(body.failure_code,tenant,event,digest,tenant,event),
        db.prepare(`INSERT INTO lab_monitor_history_v1111(recipient_key,event_id,attempt_no,action,failure_code)
          SELECT recipient_key,event_id,attempt_count,'FAIL',last_failure_code FROM lab_monitor_v1111
          WHERE recipient_key=? AND event_id=? AND payload_digest=? AND acked_at IS NULL AND attempt_count BETWEEN 1 AND 4
          ON CONFLICT(recipient_key,event_id,attempt_no,action) DO NOTHING`).bind(tenant,event,digest)
      ]);
    }
    if(action==='ack'){
      await executeBatch(db,[
        db.prepare(`UPDATE lab_monitor_v1111 SET acked_at=COALESCE(acked_at,CURRENT_TIMESTAMP),updated_at=CURRENT_TIMESTAMP
          WHERE recipient_key=? AND event_id=? AND payload_digest=? AND attempt_count BETWEEN 1 AND 4`).bind(tenant,event,digest),
        db.prepare(`INSERT INTO lab_monitor_history_v1111(recipient_key,event_id,attempt_no,action)
          SELECT recipient_key,event_id,attempt_count,'ACK' FROM lab_monitor_v1111
          WHERE recipient_key=? AND event_id=? AND payload_digest=? AND acked_at IS NOT NULL
          ON CONFLICT(recipient_key,event_id,attempt_no,action) DO NOTHING`).bind(tenant,event,digest)
      ]);
    }
    const record=await state(db,tenant,event);
    if(!record)return send(404,'SYNTHETIC_EVENT_NOT_FOUND');
    if(record.digest!==digest)return send(409,'CONFLICTING_SYNTHETIC_EVENT');
    // Explicitly distinguish budget exhaustion and ACK; never pretend no-op was a new claim.
    const code=record.acknowledged?'ACKED_SYNTHETIC':
      action==='ack'&&record.attempts===0?'CLAIM_REQUIRED':
      record.remaining===0?'ATTEMPT_LIMIT_REACHED':'PENDING_SYNTHETIC';
    return send(200,code,{event_id:event,payload_digest:digest,acknowledged:record.acknowledged,
      attempts:record.attempts,remaining_attempts:record.remaining,last_failure_code:record.last_failure_code,
      age_bucket:record.age_bucket,history:record.history,
      ...(action==='claim'?{claim_accepted:claimAccepted}:{})});
  }catch{return send(503,'D1_MONITOR_NOT_READY');}
}
