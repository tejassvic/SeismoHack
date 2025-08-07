import React, { useState, useEffect } from 'react'

function Logs() {
  // State variables for dynamic data
  const [systemLogs, setSystemLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [pagination, setPagination] = useState({ total_count: 0 });
  const [stats, setStats] = useState([]);
  const [expandedDescriptions, setExpandedDescriptions] = useState(new Set());

  // Fetch system logs from backend
  useEffect(() => {
    const fetchSystemLogs = async () => {
      setLoading(true);
      setError('');
      
      try {
        const response = await fetch(`http://localhost:9001/api/v1/system-logs?page=${currentPage}`);
        
        if (!response.ok) {
          throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        const data = await response.json();
        
        setSystemLogs(data.logs || []);
        setStats(data.stats || {});
        setTotalPages(data.pagination?.total_pages || 1);
        setPagination(data.pagination || { total_count: 0 });
        setLoading(false);
      } catch (err) {
        setError(`Failed to fetch system logs: ${err.message}`);
        setLoading(false);
      }
    };

    fetchSystemLogs();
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

  // Helper function to truncate description
  const truncateDescription = (description, maxLength = 80) => {
    if (description.length <= maxLength) {
      return description;
    }
    return description.substring(0, maxLength) + '...';
  };

  // Helper function to toggle description expansion
  const toggleDescription = (logId) => {
    const newExpanded = new Set(expandedDescriptions);
    if (newExpanded.has(logId)) {
      newExpanded.delete(logId);
    } else {
      newExpanded.add(logId);
    }
    setExpandedDescriptions(newExpanded);
  };

  // Helper function to get event type badge styling
  const getEventTypeBadge = (eventType) => {
    const baseClasses = "px-2 py-1 text-xs font-semibold rounded-full";
    
    switch (eventType) {
      case 'Seismic Event':
        return `${baseClasses} bg-red-100 text-red-800 border border-red-200`;
      case 'Map Update':
        return `${baseClasses} bg-blue-100 text-blue-800 border border-blue-200`;
      default:
        return `${baseClasses} bg-gray-100 text-gray-800 border border-gray-200`;
    }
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

  return (
    <div className="space-y-6">
      <h1 className="text-3xl font-bold text-gray-900">System Logs</h1>

      {/* Loading and Error States */}
      {loading && (
        <div className="text-center py-8">
          <div className="text-xl text-gray-600">Loading logs...</div>
        </div>
      )}

      {error && (
        <div className="text-center py-8">
          <div className="text-xl text-red-600">Error: {error}</div>
        </div>
      )}

      {!loading && !error && (
        <>
          {/* Log Summary Section */}
          <h2 className="text-2xl font-bold mb-6">Log Summary</h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
            <div className="bg-white p-6 rounded-lg shadow-md flex flex-col items-center justify-center text-center">
              <div className="text-lg font-semibold text-gray-700 mb-2">Seismic Events</div>
              <div className="text-5xl font-extrabold text-green-600">{stats.seismic_event_count}</div>
            </div>
            <div className="bg-white p-6 rounded-lg shadow-md flex flex-col items-center justify-center text-center">
              <div className="text-lg font-semibold text-gray-700 mb-2">Map Updates</div>
              <div className="text-5xl font-extrabold text-green-600">{stats.map_update_count}</div>
            </div>
            <div className="bg-white p-6 rounded-lg shadow-md flex flex-col items-center justify-center text-center">
              <div className="text-lg font-semibold text-gray-700 mb-2">Alerts Generated</div>
              <div className="text-5xl font-extrabold text-green-600">{stats.cap_alert_count}</div>
            </div>
          </div>
          {/* End Log Summary Section */}

          {/* Historical Logs Table */}
          <div>
            <h2 className="text-2xl font-bold mb-6">Historical Logs</h2>
            <div className="overflow-x-auto">
              <table className="min-w-full bg-white shadow-md rounded-lg">
                <thead>
                  <tr>
                    <th className="px-6 py-3 border-b-2 border-gray-300 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                      ID
                    </th>
                    <th className="px-6 py-3 border-b-2 border-gray-300 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                      Date
                    </th>
                    <th className="px-6 py-3 border-b-2 border-gray-300 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                      Event Type
                    </th>
                    <th className="px-6 py-3 border-b-2 border-gray-300 text-left text-xs font-semibold text-gray-600 uppercase tracking-wider">
                      Description
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {systemLogs.map((log, idx) => (
                    <tr
                      key={log.id}
                      className={`border-b border-gray-200 hover:bg-gray-50 ${idx % 2 === 1 ? 'bg-gray-50' : ''}`}
                    >
                      {/* ID Column */}
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-600 font-mono">
                        #{log.id}
                      </td>
                      
                      {/* Formatted Date Column */}
                      <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-800">
                        {formatDate(log.date)}
                      </td>
                      
                      {/* Event Type Badge Column */}
                      <td className="px-6 py-4 whitespace-nowrap text-sm">
                        <span className={getEventTypeBadge(log.event_type)}>
                          {log.event_type}
                        </span>
                      </td>
                      
                      {/* Description Column with Truncation */}
                      <td className="px-6 py-4 text-sm text-gray-800">
                        <div>
                          <span className={expandedDescriptions.has(log.id) ? '' : 'line-clamp-2'}>
                            {expandedDescriptions.has(log.id) 
                              ? log.description 
                              : truncateDescription(log.description)
                            }
                          </span>
                          {log.description.length > 80 && (
                            <button
                              onClick={() => toggleDescription(log.id)}
                              className="ml-2 text-blue-600 hover:text-blue-800 text-xs font-medium underline focus:outline-none"
                            >
                              {expandedDescriptions.has(log.id) ? 'Show Less' : 'Show More'}
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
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

export default Logs 