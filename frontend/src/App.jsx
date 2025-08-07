import { BrowserRouter as Router, Routes, Route, NavLink } from 'react-router-dom'
import Home from './pages/Home'
import ImpactMap from './pages/ImpactMap'
import Simulation from './pages/Simulation'
import Logs from './pages/Logs'
import DosAndDonts from './pages/DosAndDonts'
import './App.css'

function App() {
  return (
    <Router>
      <div className="flex h-screen">
        {/* Dark Sidebar */}
        <div className="w-64 bg-gray-800 text-white flex flex-col p-4">
          <div className="mb-8">
            <h1 className="text-xl font-bold">Seismic Link</h1>
            <p className="text-gray-400 text-sm">Seismic Response Simulator</p>
          </div>
          
          <nav className="flex-1">
            <NavLink 
              to="/" 
              className={({ isActive }) => 
                `block py-2.5 px-4 rounded transition duration-200 hover:bg-gray-700 hover:text-white ${
                  isActive ? 'bg-gray-700 text-white' : 'text-gray-300'
                }`
              }
            >
              Dashboard
            </NavLink>
            
            <NavLink 
              to="/impact/1" 
              className={({ isActive }) => 
                `block py-2.5 px-4 rounded transition duration-200 hover:bg-gray-700 hover:text-white ${
                  isActive ? 'bg-gray-700 text-white' : 'text-gray-300'
                }`
              }
            >
              Infrastructure Impact Map
            </NavLink>
            
            <NavLink 
              to="/simulate" 
              className={({ isActive }) => 
                `block py-2.5 px-4 rounded transition duration-200 hover:bg-gray-700 hover:text-white ${
                  isActive ? 'bg-gray-700 text-white' : 'text-gray-300'
                }`
              }
            >
              CAP Simulation
            </NavLink>
            
            <NavLink 
              to="/logs" 
              className={({ isActive }) => 
                `block py-2.5 px-4 rounded transition duration-200 hover:bg-gray-700 hover:text-white ${
                  isActive ? 'bg-gray-700 text-white' : 'text-gray-300'
                }`
              }
            >
              System Logs
            </NavLink>

            <NavLink 
              to="/dosanddonts" 
              className={({ isActive }) => 
                `block py-2.5 px-4 rounded transition duration-200 hover:bg-gray-700 hover:text-white ${
                  isActive ? 'bg-gray-700 text-white' : 'text-gray-300'
                }`
              }
            >
              Do's and Don'ts
            </NavLink>
          </nav>

          {/* Footer */}
          <div className="mt-auto pt-4 border-t border-gray-700">
            <p className="text-gray-400 text-xs">Hackathon Project</p>
          </div>
        </div>

        {/* Light Main Content Area */}
        <div className="flex-1 bg-white text-gray-900 overflow-y-auto p-8">
          <Routes>
            <Route path="/" element={<Home />} />
            <Route path="/impact/:eventId" element={<ImpactMap />} />
            <Route path="/simulate" element={<Simulation />} />
            <Route path="/logs" element={<Logs />} />
            <Route path="/dosanddonts" element={<DosAndDonts />} />
          </Routes>
        </div>
      </div>
    </Router>
  )
}

export default App