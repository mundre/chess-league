'use strict';
let league, payload, division = 'rapid', view = 'standings', player = '';
const categoryNames = {blitz:'Blitz',rapid:'Rapid'};
const clocks = {blitz:'3+0, 3+2 or 5+0',rapid:'10+0, 10+5, 15+0 or 15+10'};
const gamesPerPair = 3;
const $ = id => document.getElementById(id);
const escapeHTML = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const fmt = number => number === .5 ? '½' : String(number).replace('.5','½');
const profile = name => `<a href="https://www.chess.com/member/${encodeURIComponent(name)}">${escapeHTML(name)}</a>`;
const gameLink = game => /^https:\/\/www\.chess\.com\/(game\/live|live\/game)\/[0-9]+\/?$/.test(game.url) ? `<a href="${escapeHTML(game.url)}">Replay</a>` : 'Unavailable';
const date = seconds => new Date(seconds*1000).toLocaleString('en-US', {timeZone:'America/Los_Angeles',dateStyle:'medium',timeStyle:'short'});
function table(caption, headings, rows, extra='') {
  return `<div class="table-wrap"><table class="${extra}"><caption>${caption}</caption><thead><tr>${headings.map(h=>`<th scope="col">${h}</th>`).join('')}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map((c,i)=>`<td${i===headings.length-1?' class="points"':''}>${c}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}
function empty(title, text) { return `<div class="empty"><h2>${title}</h2><p>${text}</p></div>`; }
function render() {
  if (!league) return;
  $('division-wrap').hidden = view === 'standings';
  $('filter-wrap').hidden = !['fixtures','results'].includes(view);
  const visible = game => !player || game.white === player || game.black === player;
  if (view === 'standings') {
    $('content').innerHTML = `<div class="standings-grid">${['blitz','rapid'].map(key => {
      const board = payload.leaderboards[key];
      const rows = board.standings.map(r => [r.rank, profile(r.player), r.played,
        `${r.wins}–${r.draws}–${r.losses}`, fmt(r.points)]);
      const caption = `${clocks[key]} · ${board.completed_games}/${board.total_games} games counted`;
      return `<section><h2><img src="${key}.png" width="22" height="22" alt="">${categoryNames[key]}</h2>${table(caption,
        ['#','Player','Played','W–D–L','Pts'], rows, 'compact')}</section>`;
    }).join('')}</div>`;
  } else if (view === 'fixtures') {
    const fixtures = league.fixtures.filter(f => !player || f.players.includes(player));
    $('content').innerHTML = fixtures.length ? table('Three counted games per pair · choose Random colors.', ['Players','Game','Colors / result','Status'], fixtures.map(f=>[f.players.map(profile).join(' vs '),f.number,f.game?`${profile(f.game.white)} (White) ${fmt(f.game.white_score)} – ${fmt(f.game.black_score)} ${profile(f.game.black)} (Black)`:'Random',f.game?gameLink(f.game):'Pending'])) : empty('No fixtures yet', 'At least two players are needed. Join the Chess.com club to be enrolled on the next successful refresh.');
  } else if (view === 'results') {
    const results = league.results.filter(visible).slice().reverse();
    $('content').innerHTML = results.length ? table('Official games · completion times shown in Pacific time.', ['Completed (Pacific)','White','Black','Score','Game'],results.map(g=>[escapeHTML(date(g.end_time)),profile(g.white),profile(g.black),`${fmt(g.white_score)} – ${fmt(g.black_score)}`,gameLink(g)])) : empty('The board is ready', `No qualifying ${categoryNames[division]} games recorded for this selection. Play rated Standard ${clocks[division]} against a roster opponent.`);
    if (league.extra_games.length) $('content').innerHTML += `<p class="muted">${league.extra_games.length} older eligible game(s) outside the latest three per pair.</p>`;
  } else if (view === 'crosstable') {
    const players = league.standings.map(r=>r.player);
    $('content').innerHTML = table('Points and counted games for each pair.', ['Player',...players.map(escapeHTML)],players.map(p=>[profile(p),...players.map(q=>{const c=league.crosstable[p][q];return c===null?'—':`${fmt(c.points)} / ${gamesPerPair}<small>${c.played} of ${gamesPerPair} counted</small>`;})]),'cross');

  }
}
function status() {
  if(!league) return;
  const age = Date.now() - Date.parse(league.updated_at);
  let message = '';
  if (Date.now() < league.start_time * 1000) message = 'Season opens January 1.';
  else if (Date.now() >= league.end_time * 1000) message = 'Season closed.';
  else if (league.config.roster.length < 2) message = 'Awaiting more players.';
  if (age > 60 * 60 * 1000 && Date.now() < league.end_time * 1000) {
    message += ' The last refresh was over an hour ago.';
  }
  $('notice').textContent = message.trim();
  $('notice').hidden = !message;

}
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click',()=>{
  view=button.dataset.view;
  document.querySelectorAll('[data-view]').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',String(b===button));});render();
}));
function selectDivision() {
  if (!payload) return;
  league={...payload,...payload.leaderboards[division]};
}
$('division-filter').addEventListener('change',event=>{division=event.target.value;selectDivision();status();render();});
$('player-filter').addEventListener('change',event=>{player=event.target.value;render();});
async function load() {
  try {
    const response = await fetch(`data/league.json?t=${Date.now()}`, {cache:'no-store'});
    if(!response.ok) throw Error('HTTP '+response.status);
    const data = await response.json();
    if(!data.config || !data.leaderboards?.blitz || !data.leaderboards?.rapid) throw Error('Invalid league data');
    payload=data;
    selectDivision();
    $('updated').textContent='Last successful refresh: '+new Date(data.updated_at).toLocaleString('en-US',{timeZone:'America/Los_Angeles',dateStyle:'medium',timeStyle:'short'})+' Pacific';
    $('player-filter').innerHTML='<option value="">All players</option>'+data.config.roster.map(p=>`<option value="${escapeHTML(p)}">${escapeHTML(p)}</option>`).join('');
    if (!data.config.roster.includes(player)) player='';
    $('player-filter').value=player;
    status(); render();
  } catch(error) {
    $('notice').hidden = false;
    $('notice').textContent=league?'Unable to reload. Showing the last data loaded; check its timestamp below.':'League data is unavailable. Please try again shortly.';
    if(!league) $('content').innerHTML=empty('Waiting for league data','The latest update could not be loaded.');
  }
}
load();setInterval(load,5*60*1000);setInterval(status,60*1000);
