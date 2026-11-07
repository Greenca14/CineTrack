import axios from 'axios'

type ValidationError = {
  msg?: string
}

export function getApiErrorMessage(error: unknown, fallback: string): string {
  if (!axios.isAxiosError(error)) {
    return fallback
  }

  const detail: unknown = error.response?.data?.detail
  if (typeof detail === 'string') {
    return detail
  }

  if (Array.isArray(detail)) {
    const messages = detail
      .map((item: ValidationError) => item?.msg)
      .filter((message): message is string => Boolean(message))
    if (messages.length > 0) {
      return messages.join('. ')
    }
  }

  if (error.code === 'ERR_NETWORK') {
    return 'Не удалось связаться с сервером. Проверьте, запущен ли бэкенд.'
  }

  return fallback
}
