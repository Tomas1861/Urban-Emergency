import test from 'node:test'
import assert from 'node:assert/strict'
import {circuits, gateIndex, mapPaths, maps, positionAt} from '../src/showcase/patrolRoutes.js'

test('both patrol layers form closed loops and every stop lies on its route',()=>{
  for(const [id,legs] of Object.entries(mapPaths)){
    const map=maps[id]
    assert.equal(legs.length,map.stops.length)
    for(const [i,leg] of legs.entries()){
      assert.deepEqual(positionAt(leg,0),map.stops[i].point)
      assert.deepEqual(positionAt(leg,leg.duration),map.stops[(i+1)%legs.length].point)
      for(const [x,y] of leg.path)assert.ok(x>=0&&x<=map.width&&y>=0&&y<=map.height)
    }
  }
  const metres=mapPaths.venue.reduce((n,s)=>n+s.length,0)*0.05
  assert.equal(metres,123)
})
test('full tour enters at the venue gate and resumes the yard return leg',()=>{
  const tour=circuits.yard
  const firstIndoor=tour.findIndex(s=>s.map==='venue')
  assert.equal(tour[firstIndoor-1].to,gateIndex)
  assert.equal(tour[firstIndoor].from,0)
  for(const [i,leg] of tour.entries()){
    const next=tour[(i+1)%tour.length]
    if(next.map===leg.map)assert.equal(leg.to,next.from)
  }
  assert.equal(tour.at(-2).map,'venue')
  assert.equal(tour.at(-2).to,0)
  assert.equal(tour.at(-1).from,gateIndex)
  assert.equal(tour.at(-1).to,0)
  assert.ok(circuits.venue.every(s=>s.map==='venue'))
})
