'use strict';
let league, payload, division = 'rapid', view = 'standings', player = '';
const categoryNames = {blitz:'Blitz',rapid:'Rapid'};
const clocks = {blitz:'3+0, 3+2 or 5+0',rapid:'10+0, 10+5, 15+0 or 15+10'};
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
  $('filter-wrap').hidden = !['fixtures','results'].includes(view);
  const visible = game => !player || game.white === player || game.black === player;
  if (view === 'standings') {
    $('content').innerHTML = ['blitz','rapid'].map(key => `<h2 class="leaderboard-title">${categoryNames[key]} leaderboard</h2>` + table(`${clocks[key]} · Ranked by points, head-to-head, then Sonneborn–Berger. Exact ties share a rank.`, ['Rank','Player','Played','W','D','L','Left','H2H','SB','Points'], payload.leaderboards[key].standings.map(r=>[r.rank,profile(r.player),r.played,r.wins,r.draws,r.losses,r.remaining,fmt(r.head_to_head),r.sonneborn_berger,fmt(r.points)]))).join('');
  } else if (view === 'fixtures') {
    const fixtures = league.fixtures.filter(f => !player || f.players.includes(player));
    $('content').innerHTML = fixtures.length ? table('Two games per pair · choose Random color in each Chess.com challenge.', ['Players','Game','Colors / result','Status'], fixtures.map(f=>[f.players.map(profile).join(' vs '),f.number,f.game?`${profile(f.game.white)} (White) ${fmt(f.game.white_score)} – ${fmt(f.game.black_score)} ${profile(f.game.black)} (Black)`:'Random',f.game?gameLink(f.game):'Pending'])) : empty('No fixtures yet', 'At least two players are needed. Join the Chess.com club to be enrolled on the next successful refresh.');
  } else if (view === 'results') {
    const results = league.results.filter(visible).slice().reverse();
    $('content').innerHTML = results.length ? table('Official games · completion times shown in Pacific time.', ['Completed (Pacific)','White','Black','Score','Game'],results.map(g=>[escapeHTML(date(g.end_time)),profile(g.white),profile(g.black),`${fmt(g.white_score)} – ${fmt(g.black_score)}`,gameLink(g)])) : empty('The board is ready', `No qualifying ${categoryNames[division]} games recorded for this selection. Play rated Standard ${clocks[division]} against a roster opponent.`);
    if (league.extra_games.length) $('content').innerHTML += `<p class="muted">${league.extra_games.length} later eligible game(s) excluded because the pair had already completed two games.</p>`;
  } else if (view === 'crosstable') {
    const players = league.standings.map(r=>r.player);
    $('content').innerHTML = table('Each cell shows row player’s points / 2, with games played. Two games regardless of color.', ['Player',...players.map(escapeHTML)],players.map(p=>[profile(p),...players.map(q=>{const c=league.crosstable[p][q];return c===null?'—':`${fmt(c.points)} / 2<small>${c.played} of 2 played</small>`;})]),'cross');
  } else {
    $('content').innerHTML = `<article class="rules"><h2>Two colors. One league.</h2><ol><li>Find an opponent in the season roster and agree on a time.</li><li>Send a direct Chess.com challenge: <strong>Standard chess, rated. Blitz: 3+0, 3+2 or 5+0. Rapid: 10+0, 10+5, 15+0 or 15+10</strong>. Select <strong>Random</strong> for color in each challenge.</li><li>Play two games against each opponent in each category with random colors. Both games count even if you receive the same color twice.</li><li>The first two qualifying <strong>completed</strong> games between each pair in each category count, regardless of colors. Later games do not replace them. Use a time control outside all listed clocks for practice.</li><li>Games must finish from <strong>January 1, 2027 at 12:00 a.m. through May 31, 2027 at 11:59:59 p.m. Pacific</strong>. A game finishing after the cutoff does not count.</li></ol><h2>Scoring & ties</h2><p>Win: 1 · Draw: ½ · Loss: 0. Ties use points scored against all players tied on total points, then Sonneborn–Berger (opponents’ total points multiplied by your score against them). Remaining ties share a rank; names are listed alphabetically. Tiebreaks can change as results arrive. Unplayed games earn no points; no automatic forfeits.</p><h2>Roster & updates</h2><p>Club members are automatically enrolled on each successful refresh. New players receive fixtures and eligible games are checked back to the season start. Enrolled players remain in the season even if they leave the club, preserving their results.</p><p>No score submission or Chess.com password is needed. Results come from the public Chess.com API. The refresh runs on a 15-minute schedule, with possible API and scheduling delays. If a refresh fails, the last successful data stays visible. Stale data is flagged above.</p><p>For a game that should be excluded, contact the organizer with its replay link. Exclusions are recorded publicly in the league configuration.</p></article>`;
  }
}
function status() {
  if(!league) return;
  const stale = Date.now()-Date.parse(league.updated_at)>60*60*1000;
  $('notice').textContent = (league.config.roster.length<2 ? 'Awaiting more players. New club members are enrolled automatically on refresh. ' : 'First two eligible completed games per pair in each category count. Colors are random. Use another time control for practice. ') + (stale ? 'Data is over an hour old—check the last successful refresh below.' : '');
}
document.querySelectorAll('[data-view]').forEach(button => button.addEventListener('click',()=>{
  view=button.dataset.view;
  document.querySelectorAll('[data-view]').forEach(b=>{b.classList.toggle('active',b===button);b.setAttribute('aria-pressed',String(b===button));});render();
}));
function selectDivision() {
  if (!payload) return;
  league={...payload,...payload.leaderboards[division]};
  $('played').textContent=`${league.completed_games} / ${league.total_games} ${categoryNames[division]}`;
  $('remaining').textContent=league.total_games-league.completed_games;
  $('progress').textContent=league.total_games?`${Math.round(100*league.completed_games/league.total_games)}%`:'—';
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
    $('players').textContent=data.config.roster.length;
    $('season-state').textContent=data.config.roster.length<2?'Awaiting more players':Date.now()<data.start_time*1000?'Season opens January 1':Date.now()>=data.end_time*1000?'Season closed':'Season in progress';
    $('updated').textContent='Last successful refresh: '+new Date(data.updated_at).toLocaleString('en-US',{timeZone:'America/Los_Angeles',dateStyle:'medium',timeStyle:'short'})+' Pacific';
    $('player-filter').innerHTML='<option value="">All players</option>'+data.config.roster.map(p=>`<option value="${escapeHTML(p)}">${escapeHTML(p)}</option>`).join('');
    if (!data.config.roster.includes(player)) player='';
    $('player-filter').value=player;
    status(); render();
  } catch(error) {
    $('notice').textContent=league?'Unable to reload. Showing the last data loaded; check its timestamp below.':'League data is unavailable. Please try again shortly.';
    if(!league) $('content').innerHTML=empty('Waiting for league data','The latest update could not be loaded.');
  }
}
load();setInterval(load,5*60*1000);setInterval(status,60*1000);
