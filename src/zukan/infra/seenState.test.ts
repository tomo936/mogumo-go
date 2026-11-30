import { beforeEach, expect, test } from 'vitest'
import { readSeen, writeSeen } from './seenState.ts'

beforeEach(() => localStorage.clear())

test('書いたものを読める。無ければ null', () => {
  expect(readSeen('u1')).toBeNull()
  writeSeen('u1', ['hp:A', 'osm:1'])
  expect(readSeen('u1')).toEqual(['hp:A', 'osm:1'])
  expect(readSeen('u2')).toBeNull()
})

test('壊れた中身は null', () => {
  localStorage.setItem('mogumo.zukanSeen.u1', '{')
  expect(readSeen('u1')).toBeNull()
})
