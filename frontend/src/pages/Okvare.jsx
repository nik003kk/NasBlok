import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { useAuth } from '../auth/useAuth.js'

const CATEGORIES = {
  PLUMBING: 'Vodovod', ELECTRICAL: 'Elektrika', ELEVATOR: 'Dvigalo',
  HEATING: 'Ogrevanje', OTHER: 'Drugo',
}
const URGENCIES = { LOW: 'Nizka', NORMAL: 'Normalna', URGENT: 'Nujna' }
const STATUSES = {
  REPORTED: 'Prijavljeno', ASSIGNED: 'Dodeljeno', IN_PROGRESS: 'V delu',
  RESOLVED: 'Zaključeno', CONFIRMED: 'Potrjeno', REJECTED: 'Vrnjeno',
}
const MAX_PHOTO_BYTES = 5_000_000
const FIELD = 'mt-1 w-full rounded-lg border border-stone-300 bg-white px-3 py-2'
const BUTTON = 'rounded-lg bg-stone-900 px-4 py-2 font-semibold text-white disabled:opacity-50'
const DATE_FORMAT = new Intl.DateTimeFormat('sl-SI', { dateStyle: 'medium' })
const HISTORY_DATE = new Intl.DateTimeFormat('sl-SI', { dateStyle: 'medium', timeStyle: 'short' })
const ACTION_LABELS = {
  assign: 'Dodeli serviserju', start: 'Začni delo', resolve: 'Zaključi delo',
  confirm: 'Potrdi odpravo', return: 'Vrni v reševanje',
}
const NOTE_LABELS = { resolve: 'Poročilo o opravljenem delu', return: 'Obrazložitev vrnitve' }

function Choice({ label, name, options }) {
  return (
    <label className="block font-medium">
      {label}
      <select name={name} className={FIELD} defaultValue="" required>
        <option value="" disabled>Izberite</option>
        {Object.entries(options).map(([value, name]) => <option key={value} value={value}>{name}</option>)}
      </select>
    </label>
  )
}

function IssueForm({ endpoint, units, onCreated }) {
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = new FormData(form)
    const unitId = data.get('location')
    if (unitId !== 'common') {
      data.set('location', 'unit')
      data.set('unit_id', unitId)
    }
    const photo = data.get('photo')
    if (!photo.name) data.delete('photo')
    else if (photo.size >= MAX_PHOTO_BYTES) {
      setError('Fotografija mora biti manjša od 5 MB.')
      return
    }
    setError('')
    setSaving(true)
    try {
      const issue = await api(endpoint, { method: 'POST', body: data })
      onCreated(issue)
      form.reset()
    } catch (error) {
      setError(error.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <form onSubmit={submit} className="space-y-4 rounded-2xl border border-stone-200 bg-white p-5">
      <h2 className="text-xl font-bold">Prijavi okvaro</h2>
      <label className="block font-medium">
        Naslov okvare
        <input name="title" className={FIELD} required maxLength={200} />
      </label>
      <div className="grid gap-4 sm:grid-cols-2">
        <Choice label="Kategorija" name="category" options={CATEGORIES} />
        <Choice label="Nujnost" name="urgency" options={URGENCIES} />
      </div>
      <Choice label="Lokacija" name="location" options={{
        common: 'Skupni del stavbe',
        ...Object.fromEntries(units.map(([id, label]) => [id, `Stanovanje ${label}`])),
      }} />
      <label className="block font-medium">
        Fotografija (neobvezno)
        <input name="photo" type="file" accept=".jpg,.jpeg,.png,image/jpeg,image/png" className={FIELD} />
        <span className="text-sm font-normal text-stone-600">JPG ali PNG, manj kot 5 MB.</span>
      </label>
      {error && <p role="alert" className="text-red-700">{error}</p>}
      <button className={BUTTON} disabled={saving}>{saving ? 'Pošiljam …' : 'Oddaj prijavo'}</button>
    </form>
  )
}

function IssuePhoto({ endpoint }) {
  const [opened, setOpened] = useState(false)
  const [photo, setPhoto] = useState(null)
  const [error, setError] = useState('')
  useEffect(() => {
    if (!opened) return
    const controller = new AbortController()
    let url
    api(endpoint, { responseType: 'blob', signal: controller.signal }).then((blob) => {
      if (controller.signal.aborted) return
      url = URL.createObjectURL(blob)
      setPhoto(url)
    }).catch((error) => {
      if (!controller.signal.aborted) setError(error.message)
    })
    return () => {
      controller.abort()
      if (url) URL.revokeObjectURL(url)
    }
  }, [endpoint, opened])
  if (!opened) {
    return <button type="button" className="mt-2 underline" onClick={() => setOpened(true)}>Prikaži fotografijo</button>
  }
  if (error) return <p role="alert" className="text-red-700">{error}</p>
  if (!photo) return <p role="status">Nalagam fotografijo …</p>
  return <img src={photo} alt="Priložena fotografija okvare" className="mt-3 max-h-80 rounded-lg object-contain" />
}

function IssueActions({ endpoint, issue, reload }) {
  const [contractors, setContractors] = useState(null)
  const [loadError, setLoadError] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)
  const canAssign = issue.actions.includes('assign')

  useEffect(() => {
    if (!canAssign) return
    const controller = new AbortController()
    api(`${endpoint}/contractors`, { signal: controller.signal }).then(setContractors).catch((error) => {
      if (!controller.signal.aborted) setLoadError(error.message)
    })
    return () => controller.abort()
  }, [canAssign, endpoint])

  async function submit(event, action) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    const body = { action }
    if (action === 'assign') body.contractor_id = Number(values.get('contractor'))
    if (NOTE_LABELS[action]) {
      body.note = values.get('note').trim()
      if (!body.note) {
        setError('Vnesite besedilo.')
        return
      }
    }

    setSaving(true)
    setError('')
    try {
      await api(`${endpoint}/${issue.id}/transitions`, { method: 'POST', body })
      form.reset()
      await reload()
    } catch (error) {
      setError(error.message)
      if (error.status === 409) await reload()
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="space-y-3">
      {loadError && canAssign && <p role="alert" className="text-red-700">{loadError}</p>}
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {issue.actions.map((action) => {
        if (action === 'assign' && !contractors?.length) {
          if (loadError) return null
          return <p key={action} role="status">{contractors ? 'V stavbi ni serviserjev za dodelitev.' : 'Nalagam serviserje …'}</p>
        }
        return (
          <form key={action} className="space-y-2" onSubmit={(event) => submit(event, action)}>
            {action === 'assign' && (
              <Choice label="Serviser" name="contractor" options={Object.fromEntries(
                contractors.map(({ id, name, company_name }) => [id, `${name} · ${company_name}`]),
              )} />
            )}
            {NOTE_LABELS[action] && (
              <label className="block font-medium">
                {NOTE_LABELS[action]}
                <textarea name="note" className={FIELD} required maxLength={2000} />
              </label>
            )}
            <button type="submit" className={BUTTON} disabled={saving}>{ACTION_LABELS[action]}</button>
          </form>
        )
      })}
    </div>
  )
}

function IssueDetails({ endpoint, issueId, onIssueChanged }) {
  const [detail, setDetail] = useState(null)
  const [error, setError] = useState('')
  const detailUrl = `${endpoint}/${issueId}`
  useEffect(() => {
    const controller = new AbortController()
    api(detailUrl, { signal: controller.signal }).then(setDetail).catch((error) => {
      if (!controller.signal.aborted) setError(error.message)
    })
    return () => controller.abort()
  }, [detailUrl])

  async function reload() {
    try {
      const current = await api(detailUrl)
      setDetail(current)
      onIssueChanged(current)
      setError('')
    } catch (error) {
      setError(error.message)
    }
  }

  return (
    <div className="mt-4 space-y-4 border-t border-stone-200 pt-4">
      {error && <p role="alert" className="text-red-700">{error}</p>}
      {!detail && !error && <p role="status">Nalagam podrobnosti …</p>}
      {detail && (
        <>
          {detail.contractor_name && <p>Serviser: {detail.contractor_name}</p>}
          <IssueActions endpoint={endpoint} issue={detail} reload={reload} />
          <section>
            <h4 className="font-bold">Zgodovina statusov</h4>
            <ol className="mt-2 space-y-2">
              {detail.history.map((entry, index) => (
                <li key={index} className="rounded-lg bg-stone-50 p-3">
                  <p className="font-medium">{entry.from_status && `${STATUSES[entry.from_status]} → `}{STATUSES[entry.to_status]}</p>
                  <p className="text-sm text-stone-600">{entry.actor_name} · <time dateTime={entry.created_at}>{HISTORY_DATE.format(new Date(entry.created_at))}</time></p>
                  {entry.note && <p className="mt-1 whitespace-pre-wrap break-words">{entry.note}</p>}
                </li>
              ))}
            </ol>
          </section>
        </>
      )}
    </div>
  )
}

function BuildingIssues({ buildingId, manager, resident, contractor, units }) {
  const endpoint = `/buildings/${buildingId}/issues`
  const [issues, setIssues] = useState(null)
  const [recent, setRecent] = useState([])
  const [error, setError] = useState('')
  const [openIssue, setOpenIssue] = useState(null)
  useEffect(() => {
    const controller = new AbortController()
    api(endpoint, { signal: controller.signal }).then(setIssues).catch((error) => {
      if (!controller.signal.aborted) setError(error.message)
    })
    return () => controller.abort()
  }, [endpoint])

  const entries = [...recent, ...(issues ?? []).filter((issue) => !recent.some(({ id }) => id === issue.id))]
  function updateIssue(current) {
    const update = (items) => items.map((issue) => issue.id === current.id ? current : issue)
    setRecent(update)
    setIssues((items) => items && update(items))
  }

  const heading = manager ? 'Prijave v stavbi' : contractor && !resident ? 'Dodeljene okvare' : 'Moje prijave'
  return (
    <>
      {resident && <IssueForm endpoint={endpoint} units={units} onCreated={(issue) => setRecent((items) => [issue, ...items])} />}
      <section className="space-y-3">
        <h2 className="text-xl font-bold">{heading}</h2>
        {recent.length > 0 && <p role="status" className="text-green-800">Prijava je oddana.</p>}
        {error && <p role="alert" className="text-red-700">{error}</p>}
        {!error && issues === null && <p role="status">Nalagam prijave …</p>}
        {issues && !entries.length && <p>Trenutno ni prijavljenih okvar.</p>}
        <ul className="space-y-3">
          {entries.map((issue) => (
            <li key={issue.id} className="rounded-xl border border-stone-200 bg-white p-4">
              <h3 className="font-bold">{issue.title}</h3>
              <p>{STATUSES[issue.status]} · {DATE_FORMAT.format(new Date(issue.created_at))}</p>
              <p className="text-stone-600">{CATEGORIES[issue.category]} · {URGENCIES[issue.urgency]} · {issue.unit_label ? `Stanovanje ${issue.unit_label}` : 'Skupni del stavbe'}</p>
              {issue.has_photo && <IssuePhoto endpoint={`${endpoint}/${issue.id}/photo`} />}
              <div className="mt-2">
                <button
                  type="button"
                  className="font-semibold underline"
                  aria-expanded={openIssue === issue.id}
                  onClick={() => setOpenIssue((id) => id === issue.id ? null : issue.id)}
                >
                  {openIssue === issue.id ? 'Skrij podrobnosti' : 'Podrobnosti'}
                </button>
              </div>
              {openIssue === issue.id && <IssueDetails endpoint={endpoint} issueId={issue.id} onIssueChanged={updateIssue} />}
            </li>
          ))}
        </ul>
      </section>
    </>
  )
}

export default function Okvare() {
  const { building, hasRole, user } = useAuth()
  const manager = hasRole('MANAGER')
  const resident = hasRole('OWNER', 'TENANT')
  const contractor = hasRole('CONTRACTOR')
  const units = [...new Map((user?.memberships ?? [])
    .filter((member) => member.building_id === building?.id && member.unit_id && ['OWNER', 'TENANT'].includes(member.role))
    .map((member) => [member.unit_id, member.unit_label])).entries()]

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <h1 className="text-3xl font-extrabold">{contractor && !manager && !resident ? 'Moje naloge' : 'Okvare'}</h1>
      {building && (manager || resident || contractor)
        ? <BuildingIssues key={building.id} buildingId={building.id} manager={manager} resident={resident} contractor={contractor} units={units} />
        : <p>{building ? 'Za pregled okvar nimate pravic.' : 'Najprej izberite stavbo.'}</p>}
    </div>
  )
}
