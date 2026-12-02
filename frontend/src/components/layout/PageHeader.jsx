export default function PageHeader({ section, title, children }) {
  return (
    <div className="page-header">
      <div className="container">
        <nav className="crumbs" aria-label="Breadcrumb">
          <a href="#/">Home</a>
          {section && <span aria-hidden="true">/</span>}
          {section && <span>{section}</span>}
        </nav>
        <h1>{title}</h1>
        {children && <p className="lead">{children}</p>}
      </div>
    </div>
  );
}
