import { expect, test, vi } from 'vitest'
import { ApiError, searchPlaces } from './api'

function answerWith(readBody: () => Promise<unknown>, ok = true) {
  vi.stubGlobal('fetch', async () => ({ ok, json: readBody }))
}

test('a request cancelled while its body arrives is an error, not an empty answer', async () => {
  const controller = new AbortController()
  answerWith(async () => {
    controller.abort()
    throw controller.signal.reason
  })
  await expect(searchPlaces('Dallas', controller.signal)).rejects.toMatchObject({
    name: 'AbortError',
  })
})

test('a successful answer that cannot be read is an error', async () => {
  answerWith(() => Promise.reject(new SyntaxError('Unexpected end of JSON input')))
  const search = searchPlaces('Dallas', new AbortController().signal)
  await expect(search).rejects.toThrow(ApiError)
  await expect(search).rejects.toThrow('incomplete')
})

test('nested errors of the server become one message per field', async () => {
  const errors = { origin: { lat: ['A valid number is required.'] }, load_lb: ['Too heavy.'] }
  answerWith(async () => ({ detail: 'Please check the form.', errors }), false)
  await expect(searchPlaces('Dallas', new AbortController().signal)).rejects.toMatchObject({
    message: 'Please check the form.',
    fields: { origin: 'A valid number is required.', load_lb: 'Too heavy.' },
  })
})
