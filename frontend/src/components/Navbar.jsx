import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { Menu, X, ShieldCheck } from 'lucide-react';
import './Navbar.css';

export default function Navbar({ isOnline = true }) {
  const [menuOpen, setMenuOpen] = useState(false);

  const toggleMenu = () => setMenuOpen(!menuOpen);
  const closeMenu = () => setMenuOpen(false);

  return (
    <header className="vg-header">
      <div className="vg-nav-container">
        {/* Brand Logo */}
        <div className="vg-brand">
          <div className="vg-brand-badge">
            <ShieldCheck className="vg-brand-icon" size={20} />
          </div>
          <span className="vg-brand-title">VoiceGuard AI</span>
        </div>

       
        <button 
          className="vg-hamburger" 
          onClick={toggleMenu} 
          aria-label="Toggle navigation"
          type="button"
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>

      
        <nav className={`vg-nav-links ${menuOpen ? 'open' : ''}`}>
          <NavLink 
            to="/" 
            className={({ isActive }) => `vg-nav-item ${isActive ? 'active' : ''}`}
            onClick={closeMenu}
          >
            Home
          </NavLink>
          <NavLink 
            to="/agentdashboard" 
            className={({ isActive }) => `vg-nav-item ${isActive ? 'active' : ''}`}
            onClick={closeMenu}
          >
            Live Dashboard
          </NavLink>
          <NavLink 
            to="/manual-test" 
            className={({ isActive }) => `vg-nav-item ${isActive ? 'active' : ''}`}
            onClick={closeMenu}
          >
            Manual Test
          </NavLink>
          <NavLink 
            to="/calllogs" 
            className={({ isActive }) => `vg-nav-item ${isActive ? 'active' : ''}`}
            onClick={closeMenu}
          >
            Call Logs
          </NavLink>
          <NavLink 
            to="/settings" 
            className={({ isActive }) => `vg-nav-item ${isActive ? 'active' : ''}`}
            onClick={closeMenu}
          >
            Settings
          </NavLink>

         
          <div className="vg-mobile-status">
            <span 
              className="vg-status-dot" 
              style={{ backgroundColor: isOnline ? '#10b981' : '#f43f5e' }}
            ></span>
            <span>{isOnline ? 'SYSTEM ACTIVE' : 'DISCONNECTED'}</span>
          </div>
        </nav>

       
        <div className="vg-desktop-status">
          <span 
            className="vg-status-dot" 
            style={{ backgroundColor: isOnline ? '#10b981' : '#f43f5e' }}
          ></span>
          <span>{isOnline ? 'SYSTEM ACTIVE' : 'DISCONNECTED'}</span>
        </div>
      </div>
    </header>
  );
}