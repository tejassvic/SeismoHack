import React, { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'

function Home() {
  // State variables for dynamic data
  const [earthquakeEvents, setEarthquakeEvents] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [pagination, setPagination] = useState({ total_count: 0 });
  const [expandedEvents, setExpandedEvents] = useState(new Set());

  // Fetch earthquake events from backend
  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      setError('');

      try {
        const [eventRes] = await Promise.all([
          fetch(`http://localhost:9001/api/v1/earthquake-events?page=${currentPage}`)
        ]);

        // console.log('Event Response:', eventRes);
        // console.log('Log Response:', logRes);

        if (!eventRes.ok) {
          throw new Error(`HTTP error! status: ${eventRes.status}`);
        }

        const eventData = await eventRes.json();

        setEarthquakeEvents(eventData.events || []);
        setTotalPages(eventData.pagination?.total_pages || 1);
        setPagination(eventData.pagination || { total_count: 0 });
      } catch (err) {
        setError(`Failed to fetch data: ${err.message}`);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
    fetch(`http://localhost:9001/api/v1/system-logs?page=1`)
  }, [currentPage]);



  
  // Handle pagination
  const handlePreviousPage = () => {
    if (currentPage > 1) {
      setCurrentPage(currentPage - 1);
    }
  };

  const handleNextPage = () => {
    if (currentPage < totalPages) {
      setCurrentPage(currentPage + 1);
    }
  };

  const handleFirstPage = () => {
    setCurrentPage(1);
  };

  const handleLastPage = () => {
    setCurrentPage(totalPages);
  };

  const handlePageClick = (page) => {
    setCurrentPage(page);
  };

  // Generate page numbers for pagination
  const getPageNumbers = () => {
    const pages = [];
    const maxVisiblePages = 5;
    
    if (totalPages <= maxVisiblePages) {
      // Show all pages if total is small
      for (let i = 1; i <= totalPages; i++) {
        pages.push(i);
      }
    } else {
      // Show smart pagination with ellipsis
      if (currentPage <= 3) {
        // Near the beginning
        for (let i = 1; i <= 4; i++) {
          pages.push(i);
        }
        pages.push('...');
        pages.push(totalPages);
      } else if (currentPage >= totalPages - 2) {
        // Near the end
        pages.push(1);
        pages.push('...');
        for (let i = totalPages - 3; i <= totalPages; i++) {
          pages.push(i);
        }
      } else {
        // In the middle
        pages.push(1);
        pages.push('...');
        for (let i = currentPage - 1; i <= currentPage + 1; i++) {
          pages.push(i);
        }
        pages.push('...');
        pages.push(totalPages);
      }
    }
    
    return pages;
  };

  // Handle accordion toggle
  const toggleAccordion = (eventId) => {
    setExpandedEvents(prev => {
      const newSet = new Set(prev);
      if (newSet.has(eventId)) {
        newSet.delete(eventId);
      } else {
        newSet.add(eventId);
      }
      return newSet;
    });
  };

  // Helper function to format date
  const formatDate = (dateString) => {
    try {
      const date = new Date(dateString);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
        hour12: true
      });
    } catch (error) {
      return dateString; // Fallback to original string
    }
  };

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">Seismic Link Dashboard</h1>

      {/* Loading and Error States */}
      {loading && (
        <div className="text-center py-8">
          <div className="text-xl text-gray-600">Loading...</div>
        </div>
      )}

      {error && (
        <div className="text-center py-8">
          <div className="text-xl text-red-600">Error: {error}</div>
        </div>
      )}

      {!loading && !error && (
        <>
      {/* Dashboard Overview Section */}
      {/* <h2 className="text-2xl font-bold mb-6">Dashboard Overview</h2>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <div className="bg-white p-6 rounded-lg shadow-md flex flex-col items-center justify-center text-center">
          <div className="text-lg font-semibold text-gray-700 mb-2">Seismic Events</div>
              <div className="text-5xl font-extrabold text-blue-600">{SystemStats.seismic_event_count}</div>
        </div>
        <div className="bg-white p-6 rounded-lg shadow-md flex flex-col items-center justify-center text-center">
          <div className="text-lg font-semibold text-gray-700 mb-2">Map Updates</div>
          <div className="text-5xl font-extrabold text-blue-600">{SystemStats.map_update_count}</div>
        </div>
        <div className="bg-white p-6 rounded-lg shadow-md flex flex-col items-center justify-center text-center">
          <div className="text-lg font-semibold text-gray-700 mb-2">Alerts Generated</div>
          <div className="text-5xl font-extrabold text-blue-600">{SystemStats.cap_alert_count}</div>
        </div>
      </div> */}
      {/* End Dashboard Overview Section */}

<div className="w-full px-4 py-8">
  <div className="w-full bg-white border border-gray-200 rounded-lg shadow px-6 py-5">
    <p className="text-lg font-semibold text-gray-700 mb-4 text-center">
      ℹ️ Click on an event to go to map
    </p>

    <p className="text-base font-semibold text-gray-700 mb-3 text-center">
      Infrastructure Urgency Levels:
    </p>

    <div className="flex justify-center flex-wrap gap-6">
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 bg-red-500 rounded-full inline-block"></span>
        <span className="text-sm text-red-600 font-medium">High</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 bg-amber-500 rounded-full inline-block"></span>
        <span className="text-sm text-amber-600 font-medium">Medium</span>
      </div>
      <div className="flex items-center gap-2">
        <span className="w-3 h-3 bg-emerald-500 rounded-full inline-block"></span>
        <span className="text-sm text-emerald-600 font-medium">Low</span>
      </div>
    </div>
  </div>
</div>






      {/* Latest Seismic Events */}
      <div>
            <div className="flex justify-between items-center mb-6">
              <h2 className="text-2xl font-bold">Latest Seismic Events</h2>
            </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                            {earthquakeEvents.slice(0, 9).map(event => (
                <div
                  key={event.event_id}
                  className="bg-white shadow-md rounded-lg border border-gray-100 overflow-hidden hover:shadow-lg transition-shadow duration-200"
                >
                  {/* Event Header - Clickable for Routing */}
                  <Link
                    to={`/impact/${event.event_id}`}
                    className="block p-6 hover:bg-gray-50 transition-colors"
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex-1">
                        <div className="text-4xl font-bold text-red-600 mb-2">
                          {event.magnitude}
                        </div>
                        <div className="text-lg text-gray-800 mb-1">{event.event_name}</div>
                        <div className="text-sm text-gray-600 mb-1">{formatDate(event.origin_time)}</div>
                        <div className="text-sm text-gray-600">
                          Depth: {event.depth_km} km
                        </div>
                      </div>
                      
                      {/* Expand/Collapse Icon - Separate Clickable Area */}
                      {event.critical_infrastructure && event.critical_infrastructure.length > 0 && (
                        <button
                          onClick={(e) => {
                            e.preventDefault();
                            e.stopPropagation();
                            toggleAccordion(event.id);
                          }}
                          className="ml-4 p-2 hover:bg-gray-200 rounded-md transition-colors"
                          title="Toggle infrastructure details"
                        >
                          <svg 
                            className={`w-6 h-6 text-gray-500 transition-transform duration-200 ${
                              expandedEvents.has(event.id) ? 'rotate-180' : ''
                            }`}
                            fill="none" 
                            stroke="currentColor" 
                            viewBox="0 0 24 24"
                          >
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                          </svg>
                        </button>
                      )}
                    </div>
                  </Link>

                  {/* Critical Infrastructure Accordion Content */}
                  {event.critical_infrastructure && event.critical_infrastructure.length > 0 && (
                    <div 
                      className={`border-t border-gray-100 transition-all duration-200 ease-in-out ${
                        expandedEvents.has(event.id) 
                          ? 'max-h-96 opacity-100' 
                          : 'max-h-0 opacity-0'
                      } overflow-hidden`}
                    >
                      <div className="p-6 pt-4">
              <div className="text-sm text-gray-600">
                          <div className="font-semibold mb-2 text-gray-700">Critical Infrastructure:</div>
                          <div className="max-h-48 overflow-y-auto scrollbar-thin scrollbar-thumb-gray-300 scrollbar-track-gray-100">
                            <ul className="list-disc list-inside space-y-1 pr-2">
                              {event.critical_infrastructure.map((infra, index) => {
                                let textColor = "";
                                let dotColor = "";

                                if (infra.urgency === "High") {
                                  textColor = "text-red-600";
                                  dotColor = "bg-red-500";
                                } else if (infra.urgency === "Medium") {
                                  textColor = "text-amber-600";
                                  dotColor = "bg-amber-500";
                                } else if (infra.urgency === "Low") {
                                  textColor = "text-emerald-600";
                                  dotColor = "bg-emerald-500";
                                } else {
                                  textColor = "text-gray-600";
                                  dotColor = "bg-gray-400";
                                }

                                return (
                                  <li key={index} className={`flex items-center gap-2 ${textColor}`}>
                                    {infra.name}
                                    <span className={`w-3 h-3 rounded-full inline-block ${dotColor}`}></span>
                                  </li>
                                );
                              })}
                            </ul>
                          </div>
                        </div>
                                            </div>
                    </div>
                  )}
                </div>
              ))}
            </div>

            {/* Advanced Pagination Controls */}
            <div className="flex justify-center items-center mt-8">
              <nav className="flex items-center space-x-1">
                {/* First Page Button */}
                <button
                  onClick={handleFirstPage}
                  disabled={currentPage === 1}
                  className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                    currentPage === 1
                      ? 'text-gray-400 cursor-not-allowed'
                      : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
                  }`}
                  title="First page"
                >
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M15.707 15.707a1 1 0 01-1.414 0l-5-5a1 1 0 010-1.414l5-5a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 010 1.414zM7.707 15.707a1 1 0 01-1.414 0l-5-5a1 1 0 010-1.414l5-5a1 1 0 011.414 1.414L3.414 10l4.293 4.293a1 1 0 010 1.414z" clipRule="evenodd" />
                  </svg>
                </button>

                {/* Previous Button */}
                <button
                  onClick={handlePreviousPage}
                  disabled={currentPage === 1}
                  className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                    currentPage === 1
                      ? 'text-gray-400 cursor-not-allowed'
                      : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
                  }`}
                  title="Previous page"
                >
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M12.707 5.293a1 1 0 010 1.414L9.414 10l3.293 3.293a1 1 0 01-1.414 1.414l-4-4a1 1 0 010-1.414l4-4a1 1 0 011.414 0z" clipRule="evenodd" />
                  </svg>
                </button>

                {/* Page Numbers */}
                <div className="flex items-center space-x-1">
                  {getPageNumbers().map((page, index) => (
                    <div key={index}>
                      {page === '...' ? (
                        <span className="px-3 py-2 text-sm text-gray-500">...</span>
                      ) : (
                        <button
                          onClick={() => handlePageClick(page)}
                          className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                            currentPage === page
                              ? 'bg-blue-600 text-white'
                              : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
                          }`}
                        >
                          {page}
                        </button>
                      )}
            </div>
          ))}
                </div>

                {/* Next Button */}
                <button
                  onClick={handleNextPage}
                  disabled={currentPage === totalPages}
                  className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                    currentPage === totalPages
                      ? 'text-gray-400 cursor-not-allowed'
                      : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
                  }`}
                  title="Next page"
                >
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z" clipRule="evenodd" />
                  </svg>
                </button>

                {/* Last Page Button */}
                <button
                  onClick={handleLastPage}
                  disabled={currentPage === totalPages}
                  className={`px-3 py-2 text-sm font-medium rounded-md transition-colors ${
                    currentPage === totalPages
                      ? 'text-gray-400 cursor-not-allowed'
                      : 'text-gray-500 hover:text-gray-700 hover:bg-gray-100'
                  }`}
                  title="Last page"
                >
                  <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 20 20">
                    <path fillRule="evenodd" d="M4.293 4.293a1 1 0 011.414 0l5 5a1 1 0 010 1.414l-5 5a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414zM12.293 4.293a1 1 0 011.414 0l5 5a1 1 0 010 1.414l-5 5a1 1 0 01-1.414-1.414L16.586 10l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
                  </svg>
                </button>
              </nav>
            </div>

            {/* Page Info */}
            <div className="text-center mt-4 text-sm text-gray-600">
              Page {currentPage} of {totalPages} • {pagination.total_count} total items
        </div>
      </div>
        </>
      )}
    </div>
  )
}

export default Home 