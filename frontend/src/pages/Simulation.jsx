import React, { useState } from 'react'

function Simulation() {
  // Form state variables
  const [eventId, setEventId] = useState('');
  const [areaDescription, setAreaDescription] = useState('');
  const [targetServices, setTargetServices] = useState('');
  const [severity, setSeverity] = useState('');
  const [urgency, setUrgency] = useState('');

  // UI and response state variables
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [simulationResult, setSimulationResult] = useState(null);
  const [error, setError] = useState('');

  // Handle form submission
  const handleSubmit = async (e) => {
    e.preventDefault();
    setIsSubmitting(true);
    setError('');
    setSimulationResult(null);

    try {
      const response = await fetch('http://localhost:8001/api/v1/simulate', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          event_id: eventId,
          area_description: areaDescription,
          target_services: targetServices,
          severity: severity,
          urgency: urgency,
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const data = await response.json();
      setSimulationResult(data);
    } catch (err) {
      setError(`Failed to run simulation: ${err.message}`);
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">CAP Notification Simulation</h1>

      {/* Simulate CAP Dispatch Form */}
      <div className="bg-white p-8 rounded-lg shadow-md max-w-2xl mx-auto">
        <h2 className="text-2xl font-bold mb-6">Simulate CAP Dispatch</h2>
        <form onSubmit={handleSubmit}>
          {/* Event ID */}
          <div className="mb-4">
            <label htmlFor="eventId" className="block text-sm font-medium text-gray-700 mb-1">
              Event ID
            </label>
            <input
              type="text"
              id="eventId"
              name="eventId"
              value={eventId}
              onChange={(e) => setEventId(e.target.value)}
              className="block w-full border border-gray-300 rounded-md py-2 px-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Enter event ID"
            />
          </div>

          {/* Affected Area Description */}
          <div className="mb-4">
            <label htmlFor="areaDescription" className="block text-sm font-medium text-gray-700 mb-1">
              Affected Area Description
            </label>
            <textarea
              id="areaDescription"
              name="areaDescription"
              value={areaDescription}
              onChange={(e) => setAreaDescription(e.target.value)}
              rows={3}
              className="block w-full border border-gray-300 rounded-md py-2 px-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Describe the affected area"
            />
          </div>

          {/* Target Services */}
          <div className="mb-4">
            <label htmlFor="targetServices" className="block text-sm font-medium text-gray-700 mb-1">
              Target Services
            </label>
            <select
              id="targetServices"
              name="targetServices"
              value={targetServices}
              onChange={(e) => setTargetServices(e.target.value)}
              className="block w-full border border-gray-300 rounded-md py-2 px-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="" disabled>Select a service</option>
              <option value="Police">Police</option>
              <option value="Fire Department">Fire Department</option>
              <option value="Hospitals">Hospitals</option>
              <option value="Emergency Medical Services">Emergency Medical Services</option>
              <option value="Public Broadcast">Public Broadcast</option>
            </select>
          </div>

          {/* Severity */}
          <div className="mb-4">
            <label htmlFor="severity" className="block text-sm font-medium text-gray-700 mb-1">
              Severity
            </label>
            <select
              id="severity"
              name="severity"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
              className="block w-full border border-gray-300 rounded-md py-2 px-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="" disabled>Select severity</option>
              <option value="Extreme">Extreme</option>
              <option value="Severe">Severe</option>
              <option value="Moderate">Moderate</option>
              <option value="Minor">Minor</option>
              <option value="Unknown">Unknown</option>
            </select>
          </div>

          {/* Urgency */}
          <div className="mb-4">
            <label htmlFor="urgency" className="block text-sm font-medium text-gray-700 mb-1">
              Urgency
            </label>
            <select
              id="urgency"
              name="urgency"
              value={urgency}
              onChange={(e) => setUrgency(e.target.value)}
              className="block w-full border border-gray-300 rounded-md py-2 px-3 focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="" disabled>Select urgency</option>
              <option value="Immediate">Immediate</option>
              <option value="Expected">Expected</option>
              <option value="Future">Future</option>
              <option value="Past">Past</option>
              <option value="Unknown">Unknown</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={isSubmitting}
            className={`mt-6 py-2 px-4 rounded-md transition duration-200 ${
              isSubmitting
                ? 'bg-gray-400 text-gray-600 cursor-not-allowed'
                : 'bg-blue-600 text-white hover:bg-blue-700'
            }`}
          >
            {isSubmitting ? 'Simulating...' : 'Simulate Dispatch'}
          </button>
        </form>

        {/* Error Display */}
        {error && (
          <div className="mt-6 p-4 bg-red-100 border border-red-400 text-red-700 rounded-md">
            {error}
          </div>
        )}

        {/* CAP XML Output Preview */}
        <div>
          <h3 className="text-xl font-semibold mt-8 mb-4">CAP XML Output Preview</h3>
          <pre className="bg-gray-100 p-4 rounded-md border border-gray-300 overflow-x-auto text-sm">
            <code>
              {simulationResult?.cap_xml_output || `<alert>
  <identifier>EXAMPLE-123</identifier>
  <sender>seismosim@example.org</sender>
  <sent>2025-07-30T14:30:00+05:30</sent>
  <status>Actual</status>
  <msgType>Alert</msgType>
  <scope>Public</scope>
  <!-- ... more CAP XML fields ... -->
</alert>`}
            </code>
          </pre>
        </div>
      </div>

      {/* Response Simulation Section */}
      <section>
        <h2 className="text-2xl font-bold mt-12 mb-6">Response Simulation</h2>
        <p className="text-gray-700 mb-6">
          Emergency response simulation and timeline visualization will go here after a simulation is run.
        </p>
        {/* TODO: Dynamically render response simulation and timeline after simulation is run */}
      </section>

      {/* Simulation Status Section */}
      <section>
        <h2 className="text-2xl font-bold mb-6">Simulation Status</h2>
        <div className="mb-4">
          Simulation Status: 
          <span className={`font-semibold ml-2 ${
            isSubmitting 
              ? 'text-yellow-600' 
              : simulationResult 
                ? 'text-green-600' 
                : error 
                  ? 'text-red-600' 
                  : 'text-blue-600'
          }`}>
            {isSubmitting 
              ? 'In Progress' 
              : simulationResult 
                ? 'Completed' 
                : error 
                  ? 'Failed' 
                  : 'Not Started'
            }
          </span>
        </div>
        
        {/* Progress bar */}
        <div className="w-full bg-gray-200 rounded-full h-4 mb-2">
          <div 
            className={`h-4 rounded-full transition-all duration-300 ${
              isSubmitting 
                ? 'bg-yellow-500 w-2/3' 
                : simulationResult 
                  ? 'bg-green-500 w-full' 
                  : error 
                    ? 'bg-red-500 w-full' 
                    : 'bg-blue-500 w-0'
            }`}
          ></div>
        </div>
        
        <div className="text-sm text-gray-600">
          Results: 
          <span className="ml-2">
            {isSubmitting 
              ? 'Simulation in progress...' 
              : simulationResult 
                ? 'Simulation completed successfully!' 
                : error 
                  ? `Simulation failed: ${error}` 
                  : 'No simulation run yet.'
            }
          </span>
        </div>
      </section>
    </div>
  )
}

export default Simulation 