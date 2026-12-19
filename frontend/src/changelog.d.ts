declare module '*/CHANGELOG.md' {
  const releases: import('./playerReleases').Release[]
  export default releases
}
