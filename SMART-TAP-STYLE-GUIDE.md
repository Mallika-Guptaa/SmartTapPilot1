# SmartTAP Pilot Template

The purpose of this document is to provide a guide and a template to SmartTAP pilot developers that they can use when developing and designing their tools. This includes both some suggestions for the front-end style elements of the displayed web-page, as well as information about how the AgWater server connects to and serves information provided by its back-end services.

## Front-End Style Elements

All of the SmartTAP pilot tools are intended to be utilized by an end user through a webpage on the AgWater server and website, and thus the front-end components should maintain a level of visual consistancy across the website. To do this, we use React for displaying these components on the front-end, with Ant Design elements and components used. One of the most common Ant Design components we use is the \<Card> component, due to its versitility.

A pair of components that are widely used together are the \<Row> and \<Col> components, as they allow us to configure the webpage to our desired layout.

You can find more information about Ant Design here: [Ant Design of React](https://ant.design/docs/react/introduce)

Importantly, instead of using pure HTML tags in our React elements, we use Ant Design's Typography collection of components, such as \<Paragraph> (instead of \<p>), \<Title> (instead of \<h>), etc. This allows us to more precisely manage the style of all of these elements across the entire website, for the purpose of implementing light/dark mode and color-blind modes.

More information about Ant Design's Typography component collection can be found here: [Typography](https://ant.design/components/typography)

### Ant Design Typography Elements

#### \<Title>

The \<Title> tag serves the same purpose as the HTML \<h> tag, and can be styled similarly. The only major difference being that when using the \<Title> element, the user specifies the size or level of the text inside using the 'level' argument. For instance, \<Title level={3}> would be equivalent to \<h3>.

#### \<Text>

The \<Text> tag is a very simple component that can be styled in many different ways based on the specified 'type' argument and the included style configuration. Specifying a \<Text type="secondary"> will indicate that the style for "secondary" text elements should be applied to this element.

#### \<Paragraph>

This element functions in much the same way as \<Text>, but can be used to split text into cleaner and clearer groupings.

## Back-End Service Structure

Given that each SmartTAP pilot initiative is intended to tackle a different task, it is understandable that the back-end code used for each will likely be unique.

The AgWater server uses Flask to host and manage its API endpoints and the services that connect to them. This allows the AgWater server to make requests to a specific service via a specified API endpoint, and to log those requests and any errors that might arise to a log file related to that specific API and service.

In short, the pilot service would need to be running and accessible itself via HTTP requests such as GET and POST. The services usually run locally on the AgWater server itself, but this configuration will work just as well if the end service is running on a different machine, so long as it is accessible via HTTP requests.

See the *smarttap_relay.py* file for a useful template that can redirect API calls to the pilot service.