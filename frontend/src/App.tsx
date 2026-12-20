import { useEffect, useRef, useState } from 'react'
import * as Cesium from 'cesium'
import 'cesium/Build/Cesium/Widgets/widgets.css'
import type { FieldResponse, Source } from './types'

const API = 'http://127.0.0.1:8000'

function temperatureColor(value: number): Cesium.Color {
  const normalized = Math.max(0, Math.min(1, (value - 0) / 35))
  if (normalized < 0.25) return Cesium.Color.fromCssColorString('#2b83ba').withAlpha(0.72)
  if (normalized < 0.5) return Cesium.Color.fromCssColorString('#abd9e9').withAlpha(0.72)
  if (normalized < 0.7) return Cesium.Color.fromCssColorString('#ffffbf').withAlpha(0.72)
  if (normalized < 0.85) return Cesium.Color.fromCssColorString('#fdae61').withAlpha(0.72)
  return Cesium.Color.fromCssColorString('#d7191c').withAlpha(0.72)
}

function App() {
  const viewerElement = useRef<HTMLDivElement>(null)
  const viewerRef = useRef<Cesium.Viewer | null>(null)
  const [step, setStep] = useState(0)
  const [source, setSource] = useState<Source>('hybrid')
  const [departments, setDepartments] = useState<string[]>([])
  const [field, setField] = useState<FieldResponse | null>(null)
  const [playing, setPlaying] = useState(false)
  const [error, setError] = useState('')
  const [apiStatus, setApiStatus] = useState('Conectando')

  useEffect(() => {
    fetch(`${API}/api/departments`)
      .then((response) => {
        if (!response.ok) throw new Error('No se pudo conectar con la API')
        return response.json()
      })
      .then((data: string[]) => {
        setDepartments(data)
        setApiStatus('Conectada')
      })
      .catch(() => {
        setApiStatus('Desconectada')
        setError('No se pudo conectar con la API')
      })
  }, [])

  useEffect(() => {
    if (!viewerElement.current) return
    viewerRef.current = new Cesium.Viewer(viewerElement.current, {
      timeline: false,
      animation: false,
      baseLayerPicker: false,
      geocoder: false,
      homeButton: false,
      sceneModePicker: false,
      navigationHelpButton: false,
      requestRenderMode: true
    })
    viewerRef.current.camera.flyTo({
      destination: Cesium.Rectangle.fromDegrees(-81.35, -18.35, -68.65, -0.03),
      duration: 1
    })
    return () => viewerRef.current?.destroy()
  }, [])

  useEffect(() => {
    fetch(`${API}/api/field?step=${step}&source=${source}`)
      .then((response) => {
        if (!response.ok) throw new Error('Campo no disponible')
        return response.json()
      })
      .then((data: FieldResponse) => {
        setField(data)
        setApiStatus('Conectada')
        setError('')
      })
      .catch((reason: Error) => {
        setApiStatus('Desconectada')
        setError(reason.message)
      })
  }, [step, source])

  useEffect(() => {
    if (!field || !viewerRef.current) return
    const viewer = viewerRef.current
    viewer.entities.removeAll()

    const [rows, columns] = field.shape
    const rowStep = Math.max(1, Math.floor(rows / 24))
    const columnStep = Math.max(1, Math.floor(columns / 24))
    const lonStep = (field.bounds.east - field.bounds.west) / columns
    const latStep = (field.bounds.north - field.bounds.south) / rows

    for (let row = 0; row < rows; row += rowStep) {
      for (let column = 0; column < columns; column += columnStep) {
        const west = field.bounds.west + column * lonStep
        const east = west + lonStep * columnStep
        const south = field.bounds.south + row * latStep
        const north = south + latStep * rowStep
        viewer.entities.add({
          rectangle: {
            coordinates: Cesium.Rectangle.fromDegrees(west, south, east, north),
            height: Math.max(100, field.elevation[row][column]),
            extrudedHeight: Math.max(120, field.elevation[row][column] + 500),
            material: temperatureColor(field.temperatures[row][column])
          }
        })
      }
    }
    viewer.scene.requestRender()
  }, [field])

  useEffect(() => {
    if (!playing) return
    const timer = window.setInterval(() => {
      setStep((current) => (current + 1) % 24)
    }, 900)
    return () => window.clearInterval(timer)
  }, [playing])

  const mean = field
    ? field.temperatures.flat().reduce((sum, value) => sum + value, 0) /
      (field.shape[0] * field.shape[1])
    : 0

  return (
    <main>
      <header>
        <div>
          <span className="eyebrow">UNIVERSIDAD NACIONAL DEL ALTIPLANO</span>
          <h1>PERÚ THERMO-DT</h1>
        </div>
        <div className={`status ${apiStatus === 'Desconectada' ? 'offline' : ''}`}>
          <span /> API {apiStatus.toUpperCase()}
        </div>
      </header>

      <section className="workspace">
        <aside className="panel">
          <label>Departamento
            <select defaultValue="">
              <option value="" disabled>Todos los territorios</option>
              {departments.map((department) => (
                <option key={department} value={department}>{department}</option>
              ))}
            </select>
          </label>

          <label>Tipo de campo
            <select value={source} onChange={(event) => setSource(event.target.value as Source)}>
              <option value="observed">Observación</option>
              <option value="numerical">Simulación numérica</option>
              <option value="hybrid">Predicción híbrida</option>
            </select>
          </label>

          <div className="metric-card">
            <span>Temperatura media</span>
            <strong>{mean.toFixed(1)} °C</strong>
          </div>

          <div className="legend">
            <strong>Escala térmica</strong>
            {['< 10 °C', '10-18 °C', '18-24 °C', '24-30 °C', '> 30 °C'].map((label, index) => (
              <div key={label}><i style={{ background: ['#2b83ba','#abd9e9','#ffffbf','#fdae61','#d7191c'][index] }} />{label}</div>
            ))}
          </div>

          {error && <p className="error">{error}</p>}
        </aside>

        <div className="viewer-wrap">
          <div ref={viewerElement} className="cesium" />
          <div className="timeline">
            <button onClick={() => setPlaying((value) => !value)}>
              {playing ? 'Ⅱ' : '▶'}
            </button>
            <input
              aria-label="Línea temporal"
              type="range"
              min="0"
              max="23"
              value={step}
              onChange={(event) => setStep(Number(event.target.value))}
            />
            <strong>Hora {step}</strong>
          </div>
        </div>
      </section>
    </main>
  )
}

export default App
