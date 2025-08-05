import React, { useState, useEffect, useRef } from 'react'
import { useParams } from 'react-router-dom'
import { MapContainer, TileLayer, Marker, Popup, Circle, useMap } from 'react-leaflet'
import 'leaflet/dist/leaflet.css'
import MarkerClusterGroup from 'react-leaflet-cluster';

// Fix for default markers in react-leaflet
import L from 'leaflet'
delete L.Icon.Default.prototype._getIconUrl
L.Icon.Default.mergeOptions({
  iconRetinaUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon-2x.png',
  iconUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-icon.png',
  shadowUrl: 'https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.7.1/images/marker-shadow.png',
})

// ⬇️ Custom icon function goes here
const getInfrastructureIcon = (category) => {
  const iconColor = (
    category === 'Healthcare' ? '#ef4444' :
    category === 'Education' ? '#3b82f6' :
    category === 'Emergency Services' ? '#f97316' :
    category === 'Law Enforcement' ? '#8b5cf6' :
    category === 'Transport' ? '#22c55e' :
    category === 'Commercial' ? '#eab308' :
    '#6b7280'
  );

  return L.divIcon({
    className: 'custom-div-icon',
    html: `<div style="background-color: ${iconColor}; width: 12px; height: 12px; border-radius: 50%; border: 2px solid white; box-shadow: 0 0 4px rgba(0,0,0,0.3);"></div>`,
    iconSize: [12, 12],
    iconAnchor: [6, 6]
  });
};

// Component to handle map zooming and centering
function MapController({ selectedEvent }) {
  const map = useMap()
  
  useEffect(() => {
    if (selectedEvent && selectedEvent.latitude && selectedEvent.longitude) {
      map.setView([selectedEvent.latitude, selectedEvent.longitude], 12)
    }
  }, [selectedEvent, map])
  
  return null
}

function ImpactMap() {
  const { eventId } = useParams()
  const [earthquakeEvents, setEarthquakeEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selectedEvent, setSelectedEvent] = useState(null)

  useEffect(() => {
    const fetchEarthquakeEvents = async () => {
      try {
        // Fetch all earthquake events from the API
        const response = await fetch('http://localhost:8001/api/v1/earthquake-events?page=1&page_size=50')
        
        if (!response.ok) {
          setError('Failed to fetch earthquake data')
          setLoading(false)
          return
        }
        
        const data = await response.json()
        setEarthquakeEvents(data.events || [])
        if (eventId) {
          const event = data.events.find(e => e.event_id === eventId);
          if (event) {
            setSelectedEvent(event)
          }
        }
        setLoading(false)
      } catch (err) {
        setError('Network error: Unable to connect to the server')
        setLoading(false)
      }
    }

    fetchEarthquakeEvents()
  }, [])

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-gray-900 mx-auto mb-4"></div>
          <p className="text-lg text-gray-600">Loading map data...</p>
        </div>
      </div>
    )
  }

  if (error) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="text-center">
          <div className="text-red-500 text-6xl mb-4">⚠️</div>
          <h2 className="text-xl font-semibold text-gray-900 mb-2">Error Loading Data</h2>
          <p className="text-gray-600">{error}</p>
          <button 
            onClick={() => window.location.reload()} 
            className="mt-4 px-4 py-2 bg-blue-500 text-white rounded hover:bg-blue-600 transition-colors"
          >
            Try Again
          </button>
        </div>
      </div>
    )
  }

  const allInfrastructures = earthquakeEvents.flatMap((event) =>
    (event.critical_infrastructure || []).map((infrastructure, index) => ({
      ...infrastructure,
      event,
      key: `${event.event_id}-${infrastructure.id || index}`,
    }))
  );

  // Filter only valid lat/lng ones
  const validInfrastructures = allInfrastructures.filter(
    (infra) =>
      typeof infra.latitude === "number" &&
      typeof infra.longitude === "number"
  );

  const renderMarker = (infra) => (
    <Marker
      key={infra.key}
      position={[infra.latitude, infra.longitude]}
      icon={getInfrastructureIcon(infra.category)}
    >
      <Popup>
        <div className="min-w-[200px]">
          <h3 className="font-bold text-lg mb-2">
            {infra.name || "Infrastructure"}
          </h3>
          <div className="space-y-1 text-sm">
            <div>
              <span className="font-medium">Category:</span>{" "}
              {infra.category || "N/A"}
            </div>
            <div>
              <span className="font-medium">Associated Event:</span>{" "}
              {infra.event.event_name || "N/A"}
            </div>
            {infra.distance && (
              <div>
                <span className="font-medium">Distance:</span>{" "}
                {infra.distance} km
              </div>
            )}
          </div>
        </div>
      </Popup>
    </Marker>
  );

  return (
          <div className="space-y-6">
        <h1 className="text-3xl font-bold text-gray-900">Infrastructure Impact Map</h1>
        {earthquakeEvents.length > 0 && (
        <div className="bg-blue-50 border border-blue-200 rounded-lg p-4 mb-6">
          <h2 className="text-lg font-semibold text-blue-900 mb-2">Events Overview</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div>
              <span className="font-medium">Total Events:</span> {earthquakeEvents.length}
            </div>
            <div>
              <span className="font-medium">Highest Magnitude:</span> {Math.max(...earthquakeEvents.map(e => e.magnitude || 0))}
            </div>
            <div>
              <span className="font-medium">Latest Event:</span> {earthquakeEvents[0]?.origin_time?.split('T')[0] || 'N/A'}
            </div>
          </div>
        </div>
      )}
      
      {/* Map container and integration */}
      <div className="bg-white rounded-lg shadow p-6">
        <h2 className="text-xl font-semibold mb-4">Seismic Impact Visualization</h2>
        
        {/* Impact Radius Legend */}
        {earthquakeEvents.length > 0 && (
          <div className="mb-4 p-3 bg-gray-50 rounded-lg">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Impact Radius Legend (Click on event to see ranges):</h3>
            <div className="flex flex-wrap gap-4 text-xs">
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 rounded-full bg-yellow-500 border border-yellow-600"></div>
                <span>Weak Impact</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 rounded-full bg-orange-500 border border-orange-600"></div>
                <span>Moderate Impact</span>
              </div>
              <div className="flex items-center space-x-2">
                <div className="w-4 h-4 rounded-full bg-red-500 border border-red-600"></div>
                <span>Strong Impact</span>
              </div>
            </div>
          </div>
        )}
        
        <div className="bg-gray-100 rounded-lg h-96 min-h-[400px]">
          {/* Leaflet Map Container */}
          <MapContainer 
            center={earthquakeEvents.length > 0 ? [23.7337, 79.0193] : [22.5726, 88.3639]}
            zoom={earthquakeEvents.length > 0 ? 5 : 5} 
            scrollWheelZoom={true}
            className="h-full w-full"
          >
            {/* Map Controller for zooming and centering */}
            <MapController selectedEvent={selectedEvent} />
            
            {/* OpenStreetMap Tile Layer */}
            <TileLayer
              attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
              url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
            />
            
            {/* Earthquake Event Markers */}
            {earthquakeEvents.map((event, index) => (
              
              <Marker 
                key={event.event_id || index}
                position={[event.latitude, event.longitude]}
                eventHandlers={{
                  click: () => {
                    setSelectedEvent(event)
                  }
                }}
              >
                <Popup>
                  <div className="min-w-[200px]">
                    <h3 className="font-bold text-lg mb-2">{event.event_name || 'Earthquake Event'}</h3>
                    <div className="space-y-1 text-sm">
                      <div>
                        <span className="font-medium">Magnitude:</span> {event.magnitude || 'N/A'}
                      </div>
                      <div>
                        <span className="font-medium">Origin Time:</span> {event.origin_time || 'N/A'}
                      </div>
                      <div>
                        <span className="font-medium">Location:</span> {event.location || 'N/A'}
                      </div>
                      <div>
                        <span className="font-medium">Depth:</span> {event.depth_km || 'N/A'} km
                      </div>
                    </div>
                  </div>
                </Popup>
              </Marker>
            ))}
            
            {/* Range Circles - Only show for selected event */}
            {selectedEvent && (
              <>
                {/* Max Radius - Yellow (Weak Impact) */}
                {selectedEvent.max_radius_adj && (
                  <Circle
                    center={[selectedEvent.latitude, selectedEvent.longitude]}
                    radius={selectedEvent.max_radius_adj * 1000}
                    color="#eab308"
                    fillColor="#eab308"
                    fillOpacity={0.2}
                    weight={3}
                  />
                )}
                
                {/* Empirical Radius - Orange (Moderate Impact) */}
                {selectedEvent.empirical_radius_adj && (
                  <Circle
                    center={[selectedEvent.latitude, selectedEvent.longitude]}
                    radius={selectedEvent.empirical_radius_adj * 1000}
                    color="#f97316"
                    fillColor="#f97316"
                    fillOpacity={0.15}
                    weight={2}
                  />
                )}
                
                {/* Strong Radius - Red (Strong Impact) */}
                {selectedEvent.strong_radius_adj && (
                  <Circle
                    center={[selectedEvent.latitude, selectedEvent.longitude]}
                    radius={selectedEvent.strong_radius_adj * 1000}
                    color="#ef4444"
                    fillColor="#ef4444"
                    fillOpacity={0.1}
                    weight={1}
                  />
                )}
              </>
            )}
            
            {/* Critical Infrastructure Markers */}
            <MarkerClusterGroup
              chunkedLoading
              iconCreateFunction={(cluster) => {
                const count = cluster.getChildCount();
                let colorClass = 'cluster-small';

                if (count > 100) colorClass = 'cluster-large';
                else if (count > 50) colorClass = 'cluster-medium';

                return L.divIcon({
                  html: `<div class="custom-cluster-icon ${colorClass}">${count}</div>`,
                  className: 'custom-cluster-wrapper',
                  iconSize: L.point(40, 40),
                });
              }}
            >
              {earthquakeEvents.flatMap((event) =>
                (event.critical_infrastructure || []).map((infrastructure, index) => {
                  if (
                    typeof infrastructure.latitude !== "number" ||
                    typeof infrastructure.longitude !== "number"
                  )
                    return null;
                  return (
                    <Marker
                      key={`${event.event_id}-${infrastructure.id || index}`}
                      position={[infrastructure.latitude, infrastructure.longitude]}
                      icon={getInfrastructureIcon(infrastructure.category)}
                    >
                      <Popup>
                        <div className="min-w-[200px]">
                          <h3 className="font-bold text-lg mb-2">
                            {infrastructure.name || "Infrastructure"}
                          </h3>
                          <div className="space-y-1 text-sm">
                            <div>
                              <span className="font-medium">Category:</span>{" "}
                              {infrastructure.category || "N/A"}
                            </div>
                            <div>
                              <span className="font-medium">Associated Event:</span>{" "}
                              {event.event_name || "N/A"}
                            </div>
                            {infrastructure.distance && (
                              <div>
                                <span className="font-medium">Distance:</span>{" "}
                                {infrastructure.distance} km
                              </div>
                            )}
                          </div>
                        </div>
                      </Popup>
                    </Marker>
                  );
                })
              )}
            </MarkerClusterGroup>

          </MapContainer>
        </div>
      </div>

      {/* Event Details Panel */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-medium mb-4">
            {selectedEvent ? `${selectedEvent.event_name} - Infrastructure` : 'All Critical Infrastructure'}
          </h3>
          {selectedEvent ? (
            // Show selected event's infrastructure
            <div className="mt-4 space-y-2 max-h-64 overflow-y-auto">
              {selectedEvent.critical_infrastructure && selectedEvent.critical_infrastructure.length > 0 ? (
                selectedEvent.critical_infrastructure.map((infrastructure, index) => (
                  <div key={`${selectedEvent.event_id}-${infrastructure.id || index}`} className="flex items-center space-x-2 p-2 hover:bg-gray-50 rounded">
                    <div className={`w-3 h-3 rounded-full ${
                      infrastructure.category === 'Healthcare' ? 'bg-red-500' :
                      infrastructure.category === 'Education' ? 'bg-blue-500' :
                      infrastructure.category === 'Emergency Services' ? 'bg-orange-500' :
                      infrastructure.category === 'Law Enforcement' ? 'bg-purple-500' :
                      infrastructure.category === 'Transport' ? 'bg-green-500' :
                      infrastructure.category === 'Commercial' ? 'bg-yellow-500' :
                      'bg-gray-500'
                    }`}></div>
                    <div className="flex-1 text-sm">
                      <div className="font-medium">{infrastructure.name}</div>
                      <div className="text-gray-600 text-xs">
                        {infrastructure.category}
                        {infrastructure.distance && (
                          <span className="ml-1">({infrastructure.distance} km)</span>
                        )}
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <p className="text-gray-600">No infrastructure data available for this event</p>
              )}
            </div>
          ) : (
            // Show all infrastructure when no event is selected
            <div className="mt-4 space-y-2 max-h-64 overflow-y-auto">
              {earthquakeEvents.length > 0 ? (
                earthquakeEvents.map((event, eventIndex) => 
                  event.critical_infrastructure && 
                  event.critical_infrastructure.map((infrastructure, index) => (
                    <div key={`${event.event_id}-${infrastructure.id || index}`} className="flex items-center space-x-2 p-2 hover:bg-gray-50 rounded">
                      <div className={`w-3 h-3 rounded-full ${
                        infrastructure.category === 'Healthcare' ? 'bg-red-500' :
                        infrastructure.category === 'Education' ? 'bg-blue-500' :
                        infrastructure.category === 'Emergency Services' ? 'bg-orange-500' :
                        infrastructure.category === 'Law Enforcement' ? 'bg-purple-500' :
                        infrastructure.category === 'Transport' ? 'bg-green-500' :
                        infrastructure.category === 'Commercial' ? 'bg-yellow-500' :
                        'bg-gray-500'
                      }`}></div>
                      <div className="flex-1 text-sm">
                        <div className="font-medium">{infrastructure.name}</div>
                        <div className="text-gray-600 text-xs">
                          {infrastructure.category} • {event.event_name}
                          {infrastructure.distance && (
                            <span className="ml-1">({infrastructure.distance} km)</span>
                          )}
                        </div>
                      </div>
                    </div>
                  ))
                )
              ) : (
                <p className="text-gray-600">No infrastructure data available</p>
              )}
            </div>
          )}
        </div>
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-lg font-medium mb-4">
            {selectedEvent ? `${selectedEvent.event_name} - Details` : 'Overall Impact Analysis'}
          </h3>
          {selectedEvent ? (
            // Show selected event details
            <div className="mt-4 space-y-2">
              <div className="text-sm">
                <span className="font-medium">Event Name:</span> {selectedEvent.event_name}
              </div>
              <div className="text-sm">
                <span className="font-medium">Magnitude:</span> {selectedEvent.magnitude}
              </div>
              <div className="text-sm">
                <span className="font-medium">Location:</span> {selectedEvent.location}
              </div>
              <div className="text-sm">
                <span className="font-medium">Origin Time:</span> {selectedEvent.origin_time}
              </div>
              <div className="text-sm">
                <span className="font-medium">Depth:</span> {selectedEvent.depth_km} km
              </div>
              <div className="text-sm">
                <span className="font-medium">Impact Radius:</span> {selectedEvent.empirical_radius_adj} km
              </div>
              <div className="text-sm">
                <span className="font-medium">Affected Population:</span> ~{selectedEvent.affected_population?.toLocaleString() || 'N/A'}
              </div>
              <div className="text-sm">
                <span className="font-medium">Critical Infrastructure:</span> {selectedEvent.critical_infrastructure?.length || 0} facilities
              </div>
            </div>
          ) : (
            // Show overall analysis when no event is selected
            <div className="mt-4 space-y-2">
              {earthquakeEvents.length > 0 ? (
                <>
                  <div className="text-sm">
                    <span className="font-medium">Total Events:</span> {earthquakeEvents.length}
                  </div>
                  <div className="text-sm">
                    <span className="font-medium">Total Infrastructure:</span> {earthquakeEvents.reduce((total, event) => total + (event.critical_infrastructure?.length || 0), 0)} facilities
                  </div>
                  <div className="text-sm">
                    <span className="font-medium">Total Affected Population:</span> ~{earthquakeEvents.reduce((total, event) => total + (event.affected_population || 0), 0).toLocaleString()}
                  </div>
                  <div className="text-sm">
                    <span className="font-medium">Magnitude Range:</span> {Math.min(...earthquakeEvents.map(e => e.magnitude || 0))} - {Math.max(...earthquakeEvents.map(e => e.magnitude || 0))}
                  </div>
                  <div className="text-sm">
                    <span className="font-medium">Average Depth:</span> {(earthquakeEvents.reduce((total, event) => total + (event.depth_km || 0), 0) / earthquakeEvents.length).toFixed(1)} km
                  </div>
                </>
              ) : (
                <p className="text-gray-600">No analysis data available</p>
              )}
            </div>
          )}
        </div>
      </div>
      
      {/* Default message when no event is selected */}
      {!selectedEvent && earthquakeEvents.length === 0 && (
        <div className="text-center py-8 bg-gray-50 rounded-lg">
          <div className="text-gray-500 text-lg mb-2">📍</div>
          <p className="text-gray-600">No earthquake events available</p>
        </div>
      )}
      
      {/* Default message when no event is selected but events exist */}
      {!selectedEvent && earthquakeEvents.length > 0 && (
        <div className="text-center py-8 bg-gray-50 rounded-lg">
          <div className="text-gray-500 text-lg mb-2">📍</div>
          <p className="text-gray-600">Click on an event marker to see specific details</p>
        </div>
      )}
    </div>
  )
}

export default ImpactMap 