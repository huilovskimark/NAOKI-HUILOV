import type { SetupCheck } from '../types'

// The memory row also reports low RAM. Only the disk message is eligible.
export function storageWarning(checks: SetupCheck[], required: string[]): boolean {
  if (!checks.some(c => c.id === 'gamefiles' && c.status === 'ok') ||
      !checks.some(c => c.id === 'shaders' && c.status === 'ok')) return false
  if (checks.some(c => c.status === 'bad' || (required.includes(c.id) && c.status !== 'ok'))) return false
  return checks.some(c => c.status === 'warn' && !required.includes(c.id) &&
    (c.id === 'pagefile' || (c.id === 'memory' && c.detail.includes('free on the shader cache drive:'))))
}

export function confirmStorageWarning(ru: boolean): Promise<boolean> {
  const dialog = document.createElement('dialog')
  dialog.className = 'setup-review'
  dialog.setAttribute('aria-labelledby', 'storage-title')
  dialog.setAttribute('aria-describedby', 'storage-risk')
  dialog.innerHTML = `
    <h2 id="storage-title">${ru ? 'Мало свободного места' : 'Low disk space'}</h2>
    <p id="storage-risk">${ru
      ? 'Игра может вылететь при записи кэша шейдеров или нехватке виртуальной памяти (ошибка 1455). Настройки Windows не изменятся.'
      : 'The game may crash when writing the shader cache or if virtual memory runs out (error 1455). Windows settings will not change.'}</p>
    <form method="dialog" class="version-actions">
      <button class="btn sm" value="cancel" autofocus>${ru ? 'Отмена' : 'Cancel'}</button>
      <button class="btn sm primary" value="confirm">${ru ? 'Всё равно запустить' : 'Launch anyway'}</button>
    </form>`
  dialog.onkeydown = e => {
    if (e.repeat && (e.key === 'Enter' || e.key === ' ')) e.preventDefault()
  }
  document.body.append(dialog)
  return new Promise(resolve => {
    dialog.addEventListener('close', () => {
      dialog.remove()
      resolve(dialog.returnValue === 'confirm')
    }, { once: true })
    dialog.showModal()
  })
}
