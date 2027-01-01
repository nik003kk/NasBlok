import { randomUUID } from 'node:crypto'
import { expect, test } from '@playwright/test'

// Uporabniki iz backend/app/seed.py v ločeni testni bazi.
const testPassword = 'geslo1234'
const testEmail = (role) => `${role}@nasblok.si`

async function submitLogin(page, role, password = testPassword) {
  await page.getByLabel('E-poštni naslov').fill(testEmail(role))
  await page.getByLabel('Geslo', { exact: true }).fill(password)
  await page.getByRole('button', { name: 'Prijava', exact: true }).click()
}

async function login(page, role) {
  await page.goto('/prijava')
  await submitLogin(page, role)
  await expect(page.getByRole('button', { name: 'Odjava' })).toBeVisible()
}

async function logout(page) {
  await page.getByRole('button', { name: 'Odjava' }).click()
  await expect(page).toHaveURL(/\/prijava$/)
}

function issueCard(page, title) {
  return page.getByRole('listitem').filter({ has: page.getByRole('heading', { name: title, exact: true }) })
}

async function submitIssue(page, title, photo) {
  await page.getByLabel('Naslov okvare').fill(title)
  await page.getByLabel('Kategorija').selectOption({ label: 'Elektrika' })
  await page.getByLabel('Nujnost').selectOption({ label: 'Nujna' })
  await page.getByLabel('Lokacija').selectOption({ label: 'Skupni del stavbe' })
  if (photo) await page.getByLabel(/Fotografija/).setInputFiles(photo)
  await page.getByRole('button', { name: 'Oddaj prijavo' }).click()
  await expect(issueCard(page, title)).toContainText('Prijavljeno')
}

test('Najemnik se prijavi, obdrži sejo po osvežitvi in se odjavi', async ({ page }) => {
  await page.goto('/okvare')
  await expect(page).toHaveURL(/\/prijava$/)
  await submitLogin(page, 'najemnik', 'napačno-geslo')
  await expect(page.getByText('Napačen e-poštni naslov ali geslo.')).toBeVisible()
  await submitLogin(page, 'najemnik')
  await page.getByRole('link', { name: 'Okvare', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Okvare', exact: true })).toBeVisible()
  await page.reload()
  await expect(page.getByText('Nejc Najemnik', { exact: true })).toBeVisible()
  await page.goto('/glasovanja')
  await expect(page.getByRole('heading', { name: 'Ni dostopa' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Glasovanja' })).toHaveCount(0)
  await logout(page)
  await page.goto('/okvare')
  await expect(page).toHaveURL(/\/prijava$/)
})

test('Povabljeni lastnik ustvari račun in po ponovni prijavi vidi svojo stavbo', async ({ page }) => {
  const email = `lastnik-${randomUUID()}@nasblok.si`
  await page.goto('/prijava')
  await page.getByRole('link', { name: 'Ustvarite račun' }).click()
  await page.getByLabel('Koda vabila').fill('LASTNIK-TEST')
  await page.getByLabel('Ime in priimek').fill('Testni Lastnik')
  await page.getByLabel('E-poštni naslov').fill(email)
  await page.getByLabel('Geslo (vsaj 8 znakov)', { exact: true }).fill(testPassword)
  await page.getByLabel('Ponovite geslo').fill(testPassword)
  await page.getByRole('button', { name: 'Ustvari račun' }).click()
  await expect(page.getByText('Testni Lastnik', { exact: true })).toBeVisible()

  await logout(page)
  await page.getByLabel('E-poštni naslov').fill(email)
  await page.getByLabel('Geslo', { exact: true }).fill(testPassword)
  await page.getByRole('button', { name: 'Prijava', exact: true }).click()
  const header = page.getByRole('banner')
  await expect(header).toContainText('Prešernova 12')
  await expect(header).toContainText('Stanovanje 10')
})

test('Upravnik ustvari stavbo, doda stanovanje in ga preimenuje', async ({ page }) => {
  const name = `Testna stavba ${randomUUID().slice(0, 8)}`
  await login(page, 'upravnik')
  await page.getByRole('link', { name: 'Stavba in stanovanja' }).click()
  const newBuilding = page.locator('form').filter({ has: page.getByRole('heading', { name: 'Nova stavba' }) })
  await newBuilding.getByLabel('Ime', { exact: true }).fill(name)
  await newBuilding.getByLabel('Naslov', { exact: true }).fill('Testna ulica 8')
  await newBuilding.getByRole('button', { name: 'Ustvari stavbo' }).click()
  await expect(page.getByText('Nova stavba je ustvarjena. Zdaj ji dodajte stanovanja.')).toBeVisible()

  await page.getByLabel('Oznaka novega stanovanja').fill('A-01')
  await page.getByRole('button', { name: 'Dodaj stanovanje' }).click()
  const unit = page.getByRole('row').filter({ hasText: 'A-01' })
  await unit.getByRole('button', { name: 'Uredi' }).click()
  const newLabel = page.getByLabel('Nova oznaka')
  await newLabel.fill('A-02')
  await newLabel.press('Enter')
  await expect(page.getByText('Oznaka stanovanja je spremenjena.')).toBeVisible()

  await page.reload()
  const building = page.locator('form').filter({ has: page.getByRole('heading', { name: 'Podatki stavbe' }) })
  await expect(building.getByLabel('Ime', { exact: true })).toHaveValue(name)
  await expect(building.getByLabel('Naslov', { exact: true })).toHaveValue('Testna ulica 8')
  await expect(page.getByRole('row').filter({ hasText: 'A-02' })).toBeVisible()
  await expect(unit).toHaveCount(0)
})

test('Stanovalec odda okvaro s fotografijo, upravnik pa jo odpre', async ({ page }) => {
  const title = `Utripajoča luč ${randomUUID().slice(0, 8)}`
  // Enopikselna PNG-slika za preverjanje nalaganja in prikaza.
  const photo = {
    name: 'okvara.png',
    mimeType: 'image/png',
    buffer: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYGAAAAAEAAH2FzhVAAAAAElFTkSuQmCC', 'base64'),
  }
  await login(page, 'najemnik')
  await page.getByRole('link', { name: 'Okvare', exact: true }).click()
  await submitIssue(page, title, photo)
  await page.reload()
  await expect(issueCard(page, title)).toContainText('Elektrika · Nujna · Skupni del stavbe')

  await logout(page)
  await login(page, 'upravnik')
  await page.getByRole('link', { name: 'Okvare', exact: true }).click()
  const card = issueCard(page, title)
  await expect(card).toContainText('Prijavljeno')
  await card.getByRole('button', { name: 'Prikaži fotografijo' }).click()
  await expect(card.getByRole('img')).toBeVisible()
  await expect(card.getByRole('img')).toHaveJSProperty('naturalWidth', 1)
})

test('Upravnik dodeli okvaro, serviser jo zaključi in prijavitelj potrdi odpravo', async ({ page }) => {
  const title = `Okvara razsvetljave ${randomUUID().slice(0, 8)}`
  const note = 'Zamenjana je bila žarnica na hodniku.'
  const card = issueCard(page, title)
  await login(page, 'lastnik')
  await page.getByRole('link', { name: 'Okvare', exact: true }).click()
  await submitIssue(page, title)

  await logout(page)
  await login(page, 'upravnik')
  await page.getByRole('link', { name: 'Okvare', exact: true }).click()
  await card.getByRole('button', { name: 'Podrobnosti', exact: true }).click()
  await card.getByRole('combobox', { name: /^Serviser/ }).selectOption({ label: 'Sandi Serviser · Sandi servis' })
  await card.getByRole('button', { name: 'Dodeli serviserju' }).click()
  await expect(card.getByText('Prijavljeno → Dodeljeno')).toBeVisible()

  await logout(page)
  await login(page, 'serviser')
  await page.getByRole('link', { name: 'Moje naloge' }).click()
  await card.getByRole('button', { name: 'Podrobnosti', exact: true }).click()
  await card.getByRole('button', { name: 'Začni delo' }).click()
  await expect(card.getByText('Dodeljeno → V delu')).toBeVisible()
  await card.getByLabel('Poročilo o opravljenem delu').fill(note)
  await card.getByRole('button', { name: 'Zaključi delo' }).click()
  await expect(card.getByText('V delu → Zaključeno')).toBeVisible()

  await logout(page)
  await login(page, 'lastnik')
  await page.getByRole('link', { name: 'Okvare', exact: true }).click()
  await card.getByRole('button', { name: 'Podrobnosti', exact: true }).click()
  await expect(card.getByText(note)).toBeVisible()
  await card.getByRole('button', { name: 'Potrdi odpravo' }).click()
  await expect(card.getByText('Zaključeno → Potrjeno')).toBeVisible()
  await page.reload()
  await expect(card.getByText(/^Potrjeno ·/)).toBeVisible()
  await card.getByRole('button', { name: 'Podrobnosti', exact: true }).click()
  await expect(card.getByText('Zaključeno → Potrjeno')).toBeVisible()
  await expect(card.getByText(note)).toBeVisible()
})
