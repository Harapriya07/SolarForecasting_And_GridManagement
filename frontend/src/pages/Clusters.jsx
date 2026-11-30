import { MapPin } from "lucide-react";
import { MapContainer, TileLayer, Marker, Popup } from "react-leaflet";
import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { PageIntro, Panel } from "../components/UI";
import { useApi } from "../hooks/useApi";

const proposedAreas = [
  ["Patia",20.3548,85.8260],
  ["Chandrasekharpur",20.3284,85.8187],
  ["Nayapalli",20.2921,85.8140],
  ["Khandagiri",20.2565,85.7830],
  ["Saheed Nagar",20.2961,85.8420]
];

const markerIcon = new L.Icon({
  iconUrl:"https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
  iconRetinaUrl:"https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
  shadowUrl:"https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
  iconSize:[25,41], iconAnchor:[12,41]
});

export default function Clusters() {
  const { data, loading, error, refresh } = useApi("/clusters");
  const clusters = data || [];

  return <>
    <PageIntro eyebrow="GEOSPATIAL CONTEXT" title="Bhubaneswar urban clusters"
      desc="View the current backend cluster registry alongside proposed study-area context."/>
    <Panel title="Proposed study-area map" sub="Approximate geographic markers · not measured feeder or installation locations">
      <div className="map-frame">
        <MapContainer center={[20.30,85.81]} zoom={12} scrollWheelZoom={false} style={{height:"100%",width:"100%"}}>
          <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"/>
          {proposedAreas.map(([name,lat,lng]) => <Marker key={name} position={[lat,lng]} icon={markerIcon}>
            <Popup><b>{name}</b><br/>Proposed study-area context only</Popup>
          </Marker>)}
        </MapContainer>
      </div>
    </Panel>

    <Panel title="Registered backend clusters" sub="Actual records returned by GET /api/v1/clusters">
      {loading ? <div className="empty-note">Loading cluster registry...</div> :
        error ? <div className="empty-note">{error} <button onClick={refresh}>Retry</button></div> :
        <div className="cluster-grid">
          {clusters.map(c => <div className="cluster-card card" key={c.id}>
            <div className="cluster-card-icon"><MapPin/></div>
            <b>{c.name}</b>
            <span>{c.code}</span>
            <span>{[c.city,c.state].filter(Boolean).join(", ")}</span>
            <span>{c.data_scope}</span>
          </div>)}
          {!clusters.length && <div className="empty-note">No clusters registered.</div>}
        </div>
      }
    </Panel>
    <div className="empty-note">
      The current database contains one reference cluster. Proposed map markers do not imply five independent weather stations, verified rooftop installations, feeder boundaries or cluster-specific generation observations.
    </div>
  </>;
}
