import { Link as RouterLink } from 'react-router-dom';
import {
  Box,
  Container,
  Grid,
  Typography,
  Link,
  IconButton,
  Divider,
} from '@mui/material';
import TwitterIcon from '@mui/icons-material/Twitter';
import GitHubIcon from '@mui/icons-material/GitHub';
import LinkedInIcon from '@mui/icons-material/LinkedIn';

const footerLinks = [
    {
      title: 'Platform',
      links: [
        { name: 'Home', href: '/' },
        { name: 'Quizzes', href: '/quizzes' },
        { name: 'Search', href: '/search' },
      ],
    },
    {
      title: 'Resources',
      links: [
        { name: 'Documentation', href: '#' },
        { name: 'Guides', href: '#' },
        { name: 'API Status', href: '#' },
      ],
    },
    {
      title: 'Company',
      links: [
        { name: 'About', href: '#' },
        { name: 'Blog', href: '#' },
        { name: 'Careers', href: '#' },
      ],
    },
    {
      title: 'Legal',
      links: [
        { name: 'Privacy', href: '#' },
        { name: 'Terms', href: '#' },
        { name: 'Cookie Policy', href: '#' },
      ],
    },
  ];

const socialLinks = [
  { icon: <TwitterIcon />, href: 'https://twitter.com', 'aria-label': 'Twitter' },
  { icon: <GitHubIcon />, href: 'https://github.com', 'aria-label': 'GitHub' },
  { icon: <LinkedInIcon />, href: 'https://linkedin.com', 'aria-label': 'LinkedIn' },
];

const Footer = () => {
  const currentYear = new Date().getFullYear();

  return (
    <Box
      component="footer"
      sx={{
        borderTop: '1px solid',
        borderColor: 'divider',
        backgroundColor: 'background.paper',
        py: { xs: 4, md: 6 },
      }}
    >
      <Container maxWidth="lg">
        <Grid container spacing={{ xs: 4, md: 8 }}>
          <Grid item xs={12} md={5}>
            <Typography variant="h5" component="h2" gutterBottom sx={{ fontWeight: 'bold' }}>
              AI Revision Platform
            </Typography>
            <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
              Empowering students with AI-powered revision tools to enhance learning and retention.
            </Typography>
            <Box>
              {socialLinks.map((social) => (
                <IconButton
                  key={social['aria-label']}
                  component="a"
                  href={social.href}
                  target="_blank"
                  rel="noopener noreferrer"
                  aria-label={social['aria-label']}
                  sx={{ color: 'text.secondary', '&:hover': { color: 'primary.main' } }}
                >
                  {social.icon}
                </IconButton>
              ))}
            </Box>
          </Grid>
          <Grid item xs={12} md={7}>
            <Grid container spacing={{ xs: 4, md: 2 }}>
              {footerLinks.map((section) => (
                <Grid item xs={6} sm={3} key={section.title}>
                  <Typography variant="subtitle1" component="h3" gutterBottom sx={{ fontWeight: 'bold' }}>
                    {section.title}
                  </Typography>
                  <Box component="ul" sx={{ m: 0, p: 0, listStyle: 'none' }}>
                    {section.links.map((link) => (
                      <li key={link.name}>
                        <Link
                          component={RouterLink}
                          to={link.href}
                          variant="body2"
                          color="text.secondary"
                          sx={{ textDecoration: 'none', '&:hover': { color: 'primary.main' } }}
                        >
                          {link.name}
                        </Link>
                      </li>
                    ))}
                  </Box>
                </Grid>
              ))}
            </Grid>
          </Grid>
        </Grid>
        <Divider sx={{ my: { xs: 4, md: 6 } }} />
        <Box
          sx={{
            display: 'flex',
            flexDirection: { xs: 'column', sm: 'row' },
            justifyContent: 'space-between',
            alignItems: 'center',
            textAlign: 'center',
          }}
        >
          <Typography variant="body2" color="text.secondary">
            &copy; {currentYear} AI Revision Platform. All rights reserved.
          </Typography>
          <Box sx={{ mt: { xs: 1, sm: 0 } }}>
            <Typography variant="body2" color="text.secondary" component="span">
              Version 1.0.0
            </Typography>
            <Typography variant="body2" color="text.secondary" component="span" sx={{ mx: 1 }}>
              •
            </Typography>
            <Link component={RouterLink} to="#" variant="body2" color="text.secondary">
              Privacy Policy
            </Link>
            <Typography variant="body2" color="text.secondary" component="span" sx={{ mx: 1 }}>
              •
            </Typography>
            <Link component={RouterLink} to="#" variant="body2" color="text.secondary">
              Terms of Service
            </Link>
          </Box>
        </Box>
      </Container>
    </Box>
  );
};

export default Footer;
