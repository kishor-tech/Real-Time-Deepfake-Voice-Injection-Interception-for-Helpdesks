
import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import { Menu, X, ShieldCheck } from 'lucide-react';
import './Navbar.css';

export default function Navbar({ isOnline = true, userRole = 'agent' }) {
  const [menuOpen, setMenuOpen] = useState(false);

  const closeMenu = () => setMenuOpen(false);

  const customerLinks = [
    { name: 'Customer Dashboard', path: '/customer-home' },
    { name: 'Make a Call', path: '/customer-make-call' },
    { name: 'Call Logs', path: '/customer-call-logs' }
  ];

  const agentLinks = [
    { name: 'Live Dashboard', path: '/agentdashboard' },
    { name: 'Manual Test', path: '/manual-test' },
    { name: 'Call Logs', path: '/agent-call-logs' },
    { name: 'Settings', path: '/settings' }
  ];

  const navLinks =
    userRole === 'customer' ? customerLinks : agentLinks;

  return (
    <header className="vg-header">
      <div className="vg-nav-container">

        <div className="vg-brand">
          <div className="vg-brand-badge">
            <ShieldCheck className="vg-brand-icon" size={20} />
          </div>
          <span className="vg-brand-title">VoiceGuard AI</span>
        </div>

        <button
          className="vg-hamburger"
          onClick={() => setMenuOpen(!menuOpen)}
          aria-label="Toggle navigation"
          type="button"
        >
          {menuOpen ? <X size={22} /> : <Menu size={22} />}
        </button>

        <nav className={`vg-nav-links ${menuOpen ? 'open' : ''}`}>
          {navLinks.map((link) => (
            <NavLink
              key={link.path}
              to={link.path}
              end={link.path === '/'}
              className={({ isActive }) =>
                `vg-nav-item ${isActive ? 'active' : ''}`
              }
              onClick={closeMenu}
            >
              {link.name}
            </NavLink>
          ))}

          <div className="vg-mobile-status">
            <span
              className="vg-status-dot"
              style={{
                backgroundColor: isOnline ? '#10b981' : '#f43f5e'
              }}
            />
            <span>
              {isOnline ? 'SYSTEM ACTIVE' : 'DISCONNECTED'}
            </span>
          </div>
        </nav>

        <div className="vg-desktop-status">
          <span
            className="vg-status-dot"
            style={{
              backgroundColor: isOnline ? '#10b981' : '#f43f5e'
            }}
          />
          <span>
            {isOnline ? 'SYSTEM ACTIVE' : 'DISCONNECTED'}
          </span>
        </div>

      </div>
    </header>
  );
}
